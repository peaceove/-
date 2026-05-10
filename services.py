import asyncio
import os
from pathlib import Path

import httpx
import pandas as pd

_PROJECT_ROOT = Path(__file__).resolve().parent
# 使用 model_assets/，避免与根目录的 models.py（SQLAlchemy）同名目录冲突
_DEFAULT_MODEL_REL = _PROJECT_ROOT / "model_assets" / "best_classification_pipeline_25.pkl"


def _resolved_model_path() -> str:
    env_path = os.getenv("MODEL_PATH", "").strip()
    if env_path:
        return env_path
    return str(_DEFAULT_MODEL_REL)


MODEL_PATH = _resolved_model_path()

COZE_TOKEN = os.getenv("COZE_TOKEN", "").strip()
COZE_BOT_ID = os.getenv("COZE_BOT_ID", "").strip()
COZE_API_BASE = os.getenv("COZE_API_BASE", "https://api.coze.cn/v3/chat")

# 尝试加载本地模型
try:
    import joblib

    model_pipeline = joblib.load(MODEL_PATH)
    LABEL_MAP = {1: "正常健康", 2: "轻度风险", 3: "中度风险", 4: "重度认知受损"}
    HAS_LOCAL_MODEL = True
    print(f"✅ 成功加载本地模型：{MODEL_PATH}", flush=True)
except Exception as e:
    model_pipeline = None
    LABEL_MAP = {}
    HAS_LOCAL_MODEL = False
    print(f"⚠️ 未检测到本地模型，启动备用模式。({e})", flush=True)


# 前端问卷：10 项心理频率题为 0–3（从不…总是）；训练数据（原始问卷）为 1–4。
PSY_FEATURE_KEYS = (
    "goingl",
    "mindtsl",
    "whappyl",
    "depresl",
    "fearll",
    "sleeprl",
    "botherl",
    "fhopel",
    "flonel",
    "effortl",
)


def _build_row_for_sklearn_pipeline(api_payload: dict) -> dict:
    """
    复制 API 入参，将 10 项心理题从 0–3 转为训练期 1–4，并按同一量纲重算 cesd10。
    不入库：数据库仍保存用户提交的 0–3 原始项；Coze 提示仍按 0–3 描述。
    """
    row = dict(api_payload)
    # 前端/API 为 0/1；若有旧客户端传入 >1 的等级，仍按「>0 视为需协助」收敛为 1
    dep_raw = float(row.get("dependency", 0))
    row["dependency"] = 1.0 if dep_raw > 0 else 0.0

    for k in PSY_FEATURE_KEYS:
        row[k] = float(row.get(k, 0)) + 1.0

    g = row["goingl"]
    m = row["mindtsl"]
    w = row["whappyl"]
    d = row["depresl"]
    fe = row["fearll"]
    sl = row["sleeprl"]
    bo = row["botherl"]
    fh = row["fhopel"]
    fl = row["flonel"]
    ef = row["effortl"]

    # 负面项 (x-1) ∈ [0,3]；正向题 whappyl / fhopel 反向 (4-x)
    row["cesd10"] = (
        (g - 1)
        + (m - 1)
        + (4.0 - w)
        + (d - 1)
        + (fe - 1)
        + (sl - 1)
        + (bo - 1)
        + (4.0 - fh)
        + (fl - 1)
        + (ef - 1)
    )
    return row


async def evaluate_cognitive_health(data: dict, coze_user_id: str):
    # 1. 计算心理总分
    calc_dep = [
        float(data.get("goingl", 0)),
        float(data.get("mindtsl", 0)),
        3.0 - float(data.get("whappyl", 3.0)),
        float(data.get("depresl", 0)),
        float(data.get("fearll", 0)),
        float(data.get("sleeprl", 0)),
        float(data.get("botherl", 0)),
        3.0 - float(data.get("fhopel", 3.0)),
        float(data.get("flonel", 0)),
        float(data.get("effortl", 0)),
    ]
    cesd10_val = sum(calc_dep)
    data["cesd10"] = cesd10_val

    risk_evaluation = "正常健康"
    probabilities = [0.8, 0.1, 0.05, 0.05]

    if HAS_LOCAL_MODEL and model_pipeline is not None:
        try:
            model_features = _build_row_for_sklearn_pipeline(data)
            df_final = pd.DataFrame([model_features])
            column_mapping = {
                "age": "age (年龄)",
                "ragender": "ragender (性别)",
                "education_years": "education_years",
                "city": "city (城市)",
                "province": "province (省份)",
                "rural2": "rural2 (户口2分类)",
                "retire": "retire (是否退休)",
                "ea001s1": "ea001s1 (城镇职工医疗保险)",
                "srh": "srh (自评健康)",
                "slfmem": "slfmem (自评记忆)",
                "satlifez": "satlifez (生活满意度z评分)",
                "hobby": "hobby (是否有爱好)",
                "dependency": "dependency (功能依赖性)",
                "da042s4": "da042s4 (手腕疼)",
                "goingl": "goingl (过去一周无法继续我的生活的频率)",
                "mindtsl": "mindtsl (过去一周感到难以集中注意力的频率)",
                "whappyl": "whappyl (过去一周感到快乐的频率)",
                "depresl": "depresl (过去一周感到抑郁的频率)",
                "fearll": "fearll (过去一周感到恐惧的频率)",
                "sleeprl": "sleeprl (过去一周感到睡眠不安的频率)",
                "botherl": "botherl (过去一周因一些小事而烦恼的频率)",
                "fhopel": "fhopel (过去一周对未来抱有希望的频率)",
                "flonel": "flonel (过去一周感到孤独的频率)",
                "effortl": "effortl (过去一周做任何事都很费劲的频率)",
                "cesd10": "cesd10 (心理健康(30分,越大越差))",
            }
            df_final = df_final.rename(columns=column_mapping)
            df_final = df_final[list(column_mapping.values())]

            print("\n" + "=" * 40, flush=True)
            print("【X光检查】即将喂给模型的 25 维真实数据：", flush=True)
            for col in df_final.columns:
                val = df_final[col].iloc[0]
                print(f"{col}: {val} (类型: {type(val)})", flush=True)
            print("=" * 40 + "\n", flush=True)

            probs = model_pipeline.predict_proba(df_final)[0].tolist()
            pred_code = model_pipeline.predict(df_final)[0]
            risk_evaluation = LABEL_MAP.get(int(pred_code), "未知结果")
            probabilities = [round(p, 3) for p in probs]
        except Exception as e:
            print(f"❌ 模型推理出错: {e}", flush=True)

    # ================== 调用 Coze ==================
    abnormal_items = []
    if float(data.get("srh", 1)) >= 4:
        abnormal_items.append("自评身体健康状况较差")
    if float(data.get("slfmem", 1)) >= 4:
        abnormal_items.append("自评记忆力衰退明显")
    if float(data.get("satlifez", 0)) < 0:
        abnormal_items.append("近期生活满意度偏低")
    if float(data.get("hobby", 1)) == 0:
        abnormal_items.append("缺乏日常业余爱好")
    if float(data.get("dependency", 0)) > 0:
        abnormal_items.append("日常活动功能受限(需要他人协助)")
    if cesd10_val >= 10:
        abnormal_items.append(f"心理情绪状态不佳(抑郁量表得分较高：{cesd10_val}分)")

    abnormal_str = (
        "、".join(abnormal_items)
        if abnormal_items
        else "各项基础生理与心理指标均保持在良好范围"
    )

    gender_str = "男" if data.get("ragender") == 1.0 else "女"
    rural_str = "农村" if data.get("rural2") == 1.0 else "城镇"
    retire_str = "已退休" if data.get("retire") == 1.0 else "未退休"
    med_str = "有" if data.get("ea001s1") == 1.0 else "无"
    hobby_str = "有" if data.get("hobby") == 1.0 else "无"
    _dep_raw = float(data.get("dependency", 0))
    dep_str = "需要他人协助" if _dep_raw >= 0.5 else "独立自理"
    pain_str = "有" if data.get("da042s4") == 1.0 else "无"

    full_profile_str = f"""
        1. 【基础背景】：年龄 {data.get('age')}岁，性别 {gender_str}，受教育年限 {data.get('education_years')}年，{data.get('province')}{data.get('city')}，{rural_str}户口，{retire_str}，职工医保：{med_str}。
        2. 【生活与躯体】：自评健康 {data.get('srh')}/5，自评记忆 {data.get('slfmem')}/5，生活满意度 {data.get('satlifez')} (范围-3到3)，业余爱好：{hobby_str}，功能依赖：{dep_str}，关节疼痛：{pain_str}。
        3. 【心理量表(发生频率 0从不-3总是)】：
           - 负面情绪：无法继续生活({data.get('goingl')})，难集中注意力({data.get('mindtsl')})，抑郁({data.get('depresl')})，恐惧({data.get('fearll')})，睡眠不安({data.get('sleeprl')})，因小事烦恼({data.get('botherl')})，孤独({data.get('flonel')})，做事费劲({data.get('effortl')})
           - 正向情绪：感到快乐({data.get('whappyl')})，抱有希望({data.get('fhopel')})
           - 心理量表总分：{cesd10_val}/30分
        """

    prompt = (
        f"后台评估患者的认知风险最终评级为：【{risk_evaluation}】。\n\n"
        f"【重点关注的异常薄弱指标】\n"
        f"{abnormal_str}\n\n"
        f"【患者 25 维完整健康档案】\n"
        f"{full_profile_str}\n\n"
        f"任务要求：\n"
        f"请结合患者的完整背景档案，以及系统识别出的薄弱指标，强制检索知识库，为该患者生成客观、严谨、具有针对性的干预报告。"
    )

    ai_analysis = ""
    if not COZE_TOKEN or not COZE_BOT_ID:
        ai_analysis = (
            "⚠️ **未配置 Coze 接口**\n\n"
            "请在环境变量或 `.env` 中设置 `COZE_TOKEN` 与 `COZE_BOT_ID` 后重启后端服务。\n"
            "切勿将 Token 提交到版本库；若在仓库中曾泄露过 Token，请在 Coze 平台立即轮换。\n"
        )
    else:
        headers = {"Authorization": f"Bearer {COZE_TOKEN}", "Content-Type": "application/json"}
        payload = {
            "bot_id": COZE_BOT_ID,
            "user_id": coze_user_id,
            "stream": False,
            "auto_save_history": True,
            "additional_messages": [{"role": "user", "content": prompt, "content_type": "text"}],
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(COZE_API_BASE, headers=headers, json=payload)
                chat_data = resp.json()

                if chat_data.get("code") != 0:
                    raise Exception(f"Chat请求被平台拒绝: {chat_data}")

                chat_id = chat_data["data"]["id"]
                conv_id = chat_data["data"]["conversation_id"]

                retrieve_url = f"{COZE_API_BASE}/retrieve?conversation_id={conv_id}&chat_id={chat_id}"

                poll_count = 0
                while poll_count < 60:
                    await asyncio.sleep(1)
                    poll = await client.get(retrieve_url, headers=headers)
                    poll_data = poll.json()

                    if poll_data.get("code") != 0:
                        raise Exception(f"轮询状态失败: {poll_data}")

                    status = poll_data["data"]["status"]
                    if status == "completed":
                        break
                    if status in ["failed", "canceled", "requires_action"]:
                        last_err = poll_data["data"].get("last_error", "未知异常")
                        raise Exception(f"模型生成被中断，当前状态: {status}，附带信息: {last_err}")

                    poll_count += 1

                if poll_count >= 60:
                    raise Exception("生成报告已超过 60 秒，请求超时。")

                msg_resp = await client.get(
                    f"{COZE_API_BASE}/message/list?conversation_id={conv_id}&chat_id={chat_id}",
                    headers=headers,
                )
                for msg in msg_resp.json().get("data", []):
                    if msg.get("type") == "answer":
                        ai_analysis = msg.get("content")

                if not ai_analysis:
                    raise Exception("Coze 返回成功，但没提取到 type='answer' 的正文内容。")

        except Exception as e:
            import traceback

            print(f"\n❌ Coze API 彻底失败:\n{traceback.format_exc()}\n", flush=True)

            ai_analysis = f"""⚠️ **Coze AI 接口调用失败**

**底层拦截到的错误信息**：
`{str(e)}`

**常见排查指南**：
1. **未发布**：去 Coze 平台点右上角发布，务必勾选 `Bot as API`。
2. **Token 问题**：刚生成的 `pat_` Token 是否过期？是否勾选了相应的 Chat 权限？
3. **接口超限**：确保国内网络畅通，以及账号额度未满。
"""

    return {
        "risk_evaluation": risk_evaluation,
        "probabilities": probabilities,
        "ai_analysis": ai_analysis,
        "cesd10_calculated": cesd10_val,
    }
