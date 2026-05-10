"""
基于「波5_分类_1(特征筛选)数据.xlsx」训练 MLP 分类管线。

针对当前数据集已做的约定：
- city/province：名义变量 → OneHotEncoder（不用 OrdinalEncoder）。
- cog_grade 极度不平衡（如 3 类远多于 1、2）→ balanced sample_weight；并做分层划分看泛化。
- 特征完全一致但标签冲突的样本 → 整组剔除后再训练。
"""
from __future__ import annotations

import ast
import os
from pathlib import Path

import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import classification_report, balanced_accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

ROOT = Path(__file__).resolve().parent

# 名义类别：绝无顺序语义，严禁 OrdinalEncoder
NOMINAL_CAT_COLS = [
    "city (城市)",
    "province (省份)",
]

RANDOM_STATE = 42
TEST_SIZE = 0.2


def _resolve_nominal_and_numeric_columns(X: pd.DataFrame, feature_list: list[str]) -> tuple[list[str], list[str]]:
    """名义列显式指定；其余 object/category 也按名义处理；剩余为数值列。"""
    nominal = [c for c in NOMINAL_CAT_COLS if c in X.columns]
    for c in X.select_dtypes(include=["object", "category"]).columns:
        if c not in nominal:
            nominal.append(c)
    numeric = [c for c in feature_list if c in X.columns and c not in nominal]
    return nominal, numeric


def _clean_ambiguous_and_dedupe_features(
    df: pd.DataFrame, features: list[str], label_col: str
) -> tuple[pd.DataFrame, int, int]:
    """
    1) 去掉「特征组合相同但 label 不一致」的所有行（避免标签噪声）。
    2) 特征完全相同的重复行只保留一条。
    返回：(清洗后表, 剔除的矛盾行数, 纯重复去重行数)
    """
    use = df[features + [label_col]].copy()
    nu = use.groupby(features, dropna=False, sort=False)[label_col].transform("nunique")
    ambiguous_mask = nu > 1
    n_ambiguous = int(ambiguous_mask.sum())
    cleaned = use.loc[~ambiguous_mask].copy()
    before = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=features, keep="first").reset_index(drop=True)
    n_dup_drop = before - len(cleaned)
    return cleaned, n_ambiguous, n_dup_drop


def _cast_nominal_to_string(X: pd.DataFrame, categorical_cols: list[str]) -> pd.DataFrame:
    """与线上一致：城市/省份以字符串进入 OneHotEncoder；避免 int/str 混用。"""
    X = X.copy()
    for c in categorical_cols:
        if c in X.columns:
            X[c] = X[c].astype(str)
    return X


# ==========================================
# 1. 读取最优超参数
# ==========================================
print("🔍 正在解析最优模型超参数...")
model_info_df = pd.read_excel(ROOT / "最优模型.xlsx")
mlp_row = model_info_df[model_info_df["模型名称"] == "MLP"].iloc[0]
best_params = ast.literal_eval(mlp_row["最优超参数"])
print(f"✅ 成功读取到 MLP 超参数: {best_params}")

best_params["random_state"] = RANDOM_STATE
best_params["max_iter"] = 800

# ==========================================
# 2. 读取数据、对齐列名、清洗矛盾样本
# ==========================================
print("📂 读取真实训练数据中...")
df = pd.read_excel(ROOT / "波5_分类_1(特征筛选)数据.xlsx")

features = [
    "age (年龄)", "ragender (性别)", "education_years", "city (城市)", "province (省份)",
    "rural2 (户口2分类)", "retire (是否退休)", "ea001s1 (城镇职工医疗保险)", "srh (自评健康)",
    "slfmem (自评记忆)", "satlifez (生活满意度z评分)", "hobby (是否有爱好)", "dependency (功能依赖性)",
    "da042s4 (手腕疼)", "goingl (过去一周无法继续我的生活的频率)", "mindtsl (过去一周感到难以集中注意力的频率)",
    "whappyl (过去一周感到快乐的频率)", "depresl (过去一周感到抑郁的频率)", "fearll (过去一周感到恐惧的频率)",
    "sleeprl (过去一周感到睡眠不安的频率)", "botherl (过去一周因一些小事而烦恼的频率)", "fhopel (过去一周对未来抱有希望的频率)",
    "flonel (过去一周感到孤独的频率)", "effortl (过去一周做任何事都很费劲的频率)", "cesd10 (心理健康(30分,越大越差))",
]

LABEL_COL = "cog_grade"

actual_cols = df.columns.tolist()
for f in features:
    if f not in actual_cols:
        for col in actual_cols:
            if f in col:
                df.rename(columns={col: f}, inplace=True)
                break

missing = [f for f in features if f not in df.columns]
if missing:
    raise ValueError(f"数据缺少特征列: {missing}")

clean_df, n_ambiguous, n_dup_drop = _clean_ambiguous_and_dedupe_features(df, features, LABEL_COL)
if n_ambiguous:
    print(f"⚠️ 已剔除特征相同但 {LABEL_COL} 不一致的样本行数: {n_ambiguous}")
if n_dup_drop:
    print(f"ℹ️ 特征与标签完全一致的去重删除行数: {n_dup_drop}")

X = clean_df[features]
y = clean_df[LABEL_COL]

print("\n📊 清洗后样本量:", len(X))
print(f"📊 {LABEL_COL} 分布:\n{y.value_counts().sort_index()}")
ratio_max = y.value_counts().max() / y.value_counts().min()
print(f"\n⚠️ 类别不平衡约 {ratio_max:.0f}:1（最多类/最少类）；已使用 balanced sample_weight。\n")

categorical_cols, numeric_cols = _resolve_nominal_and_numeric_columns(X, features)
print(f"🔤 名义列（One-Hot）: {categorical_cols}")
for c in categorical_cols:
    print(f"     · {c}: {X[c].nunique(dropna=False)} 个取值")
print(f"🔢 数值列: {len(numeric_cols)} 项\n")

X = _cast_nominal_to_string(X, categorical_cols)

# ==========================================
# 3. 预处理 + MLP
# ==========================================
numeric_transformer = Pipeline(
    steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ]
)

categorical_transformer = Pipeline(
    steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        (
            "encoder",
            OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=False,
            ),
        ),
    ]
)

transformers = [("num", numeric_transformer, numeric_cols)]
if categorical_cols:
    transformers.append(("cat", categorical_transformer, categorical_cols))

preprocessor = ColumnTransformer(transformers=transformers)

mlp_clf = MLPClassifier(**best_params)

pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        ("classifier", mlp_clf),
    ]
)

# ==========================================
# 4. 分层留出集评估 → 全量重训落盘
# ==========================================
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=TEST_SIZE,
    random_state=RANDOM_STATE,
    stratify=y,
)

sw_train = compute_sample_weight(class_weight="balanced", y=y_train)
print(f"⚙️ 分层划分 train={len(X_train)} / test={len(X_test)}，拟合训练集…")
pipeline.fit(X_train, y_train, classifier__sample_weight=sw_train)

y_pred_test = pipeline.predict(X_test)
print("\n📋 留出测试集 classification_report（更接近线上泛化）:")
print(classification_report(y_test, y_pred_test, digits=3))
print(f"Balanced accuracy (holdout): {balanced_accuracy_score(y_test, y_pred_test):.4f}")

# 部署用：全量数据重训（充分利用样本；权重仍缓解不平衡）
sw_full = compute_sample_weight(class_weight="balanced", y=y)
pipeline_final = clone(pipeline)
print("\n⚙️ 使用全量数据重新拟合（用于导出 pkl）…")
pipeline_final.fit(X, y, classifier__sample_weight=sw_full)

y_pred_full = pipeline_final.predict(X)
print("\n📋 全量拟合后训练集指标（易偏高，仅作对照）:")
print(classification_report(y, y_pred_full, digits=3))
print(f"Balanced accuracy (full fit, train): {balanced_accuracy_score(y, y_pred_full):.4f}")

# ==========================================
# 5. 保存
# ==========================================
save_dir = ROOT / "model_assets"
save_dir.mkdir(parents=True, exist_ok=True)

model_path = save_dir / "best_classification_pipeline_25.pkl"
joblib.dump(pipeline_final, model_path)

print(f"\n🎉 训练完成！模型已保存至: {model_path}")
print("⚠️ 请将线上 model_assets 中 pkl 与此文件同步；推理时 city/province 须为字符串且列名与训练一致。")
