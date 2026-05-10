"""
认知健康综合管理平台 - 统一应用
单一 Streamlit 应用，支持两种身份：普通用户、管理员
"""

import os
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from streamlit_echarts import st_echarts
import requests
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json

# 页面配置
st.set_page_config(
    page_title="认知健康管理平台",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

# 适老化样式：引导页、侧边栏登录、普通用户主区（管理员登录后不注入）
USER_ELDERLY_CSS = """
<style>
    [data-testid="stAppViewContainer"] {
        font-size: 1.28rem !important;
        line-height: 1.65 !important;
    }
    [data-testid="stAppViewContainer"] h1 {
        font-size: 3.15rem !important;
        line-height: 1.18 !important;
        font-weight: 900 !important;
    }
    [data-testid="stAppViewContainer"] h2 {
        font-size: 2.45rem !important;
        line-height: 1.22 !important;
        font-weight: 800 !important;
    }
    [data-testid="stAppViewContainer"] h3 {
        font-size: 2rem !important;
        line-height: 1.28 !important;
        font-weight: 700 !important;
    }
    [data-testid="stAppViewContainer"] p,
    [data-testid="stAppViewContainer"] li {
        font-size: 1.28rem !important;
        line-height: 1.65 !important;
    }

    section[data-testid="stSidebar"] {
        font-size: 1.22rem !important;
    }
    section[data-testid="stSidebar"] label {
        font-size: 1.24rem !important;
        font-weight: 600 !important;
    }
    section[data-testid="stSidebar"] input {
        font-size: 1.28rem !important;
        min-height: 2.9rem !important;
    }
    section[data-testid="stSidebar"] button {
        font-size: 1.22rem !important;
        min-height: 3rem !important;
        padding: 0.65rem 1rem !important;
        border-radius: 12px !important;
    }

    .block-container {
        padding-top: 1.25rem !important;
        padding-bottom: 2rem !important;
        max-width: min(92rem, 96vw) !important;
    }

    section[data-testid="stTextInput"] label,
    section[data-testid="stRadio"] label,
    section[data-testid="stCheckbox"] label,
    section[data-testid="stSelectbox"] label,
    section[data-testid="stSlider"] label,
    section[data-testid="stMultiSelect"] label {
        font-size: 1.34rem !important;
        font-weight: 600 !important;
    }

    section[data-testid="stTextInput"] input {
        font-size: 1.36rem !important;
        min-height: 3.1rem !important;
        padding: 0.65rem 0.9rem !important;
        border-radius: 10px !important;
    }

    section[data-testid="stSelectbox"] [data-baseweb="select"] > div {
        font-size: 1.32rem !important;
        min-height: 3rem !important;
    }

    section[data-testid="stRadio"] div[role="radiogroup"] label,
    section[data-testid="stCheckbox"] label {
        font-size: 1.34rem !important;
        line-height: 1.55 !important;
    }

    .stButton > button {
        font-size: 1.34rem !important;
        font-weight: 700 !important;
        padding: 0.88rem 1.35rem !important;
        min-height: 3.45rem !important;
        border-radius: 12px !important;
    }

    [data-testid="stTabs"] button[data-baseweb="tab"] {
        font-size: 1.28rem !important;
        padding: 0.72rem 1.05rem !important;
        min-height: 3rem !important;
    }

    [data-testid="stAlert"] p {
        font-size: 1.28rem !important;
        line-height: 1.65 !important;
    }

    [data-testid="stCaptionContainer"] {
        font-size: 1.2rem !important;
    }

    [data-testid="stExpander"] summary {
        font-size: 1.34rem !important;
        font-weight: 600 !important;
    }

    div[data-testid="stMarkdownContainer"] {
        font-size: 1.28rem !important;
    }

    section[data-testid="stSlider"] {
        padding-top: 0.35rem !important;
        padding-bottom: 1.1rem !important;
    }

    .user-profile-summary {
        font-size: 1.28rem !important;
    }
    .user-profile-summary .up-label {
        font-size: 1.22rem !important;
    }

    [data-testid="stDataFrame"] {
        font-size: 1.18rem !important;
    }
</style>
"""

# 注入样式（高级 SaaS：浅底、细边框、靛紫强调）
st.markdown("""
    <style>
    .stAppDeployButton {display:none;}
    #MainMenu {visibility: hidden;}

    /* 整页背景（与侧边栏、主区统一浅色调） */
    .stApp {
        background: linear-gradient(180deg, #eef2ff 0%, #f1f5f9 48%, #e8edf5 100%) !important;
        background-attachment: fixed !important;
    }
    /* 消除顶端一条默认白底（顶栏 / 主容器与页面背景不一致） */
    header[data-testid="stHeader"] {
        background-color: #eef2ff !important;
    }
    [data-testid="stToolbar"] {
        background-color: transparent !important;
    }
    [data-testid="stDecoration"] {
        background-image: none !important;
        background-color: #eef2ff !important;
    }
    [data-testid="stAppViewContainer"] > .main {
        background-color: transparent !important;
    }
    section[data-testid="stSidebar"] > div {
        background-color: rgba(248, 250, 252, 0.92) !important;
    }

    /* ========== 全局表单控件：与单选/下拉一致（白底 #fff · 浅灰边 #cbd5e1 · 圆角 8px） ========== */
    [data-testid="stTextInput"] [data-baseweb="input"],
    [data-testid="stTextInput"] [data-baseweb="input"] > div,
    [data-testid="stTextArea"] [data-baseweb="textarea"],
    [data-testid="stTextArea"] [data-baseweb="textarea"] > div {
        background-color: #ffffff !important;
        background-image: none !important;
    }
    [data-testid="stTextInput"] [data-baseweb="input"],
    [data-testid="stTextArea"] [data-baseweb="textarea"] {
        border: 1px solid #cbd5e1 !important;
        border-radius: 8px !important;
        box-shadow: none !important;
    }
    [data-testid="stTextInput"] [data-baseweb="input"]:focus-within,
    [data-testid="stTextArea"] [data-baseweb="textarea"]:focus-within {
        border-color: #94a3b8 !important;
        box-shadow: 0 0 0 1px rgba(148, 163, 184, 0.45) !important;
    }
    [data-testid="stTextInput"] [data-baseweb="input"] input,
    [data-testid="stTextArea"] [data-baseweb="textarea"] textarea {
        background-color: transparent !important;
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
        color: #0f172a !important;
    }

    [data-testid="stSelectbox"] [data-baseweb="select"],
    [data-testid="stMultiSelect"] [data-baseweb="select"] {
        background-color: #ffffff !important;
        background-image: none !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 8px !important;
        box-shadow: none !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] > div,
    [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
        background-color: transparent !important;
        background-image: none !important;
        color: #0f172a !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"]:focus-within,
    [data-testid="stMultiSelect"] [data-baseweb="select"]:focus-within {
        border-color: #94a3b8 !important;
        box-shadow: 0 0 0 1px rgba(148, 163, 184, 0.45) !important;
    }

    div[data-baseweb="popover"] ul,
    div[data-baseweb="menu"] ul {
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 8px !important;
        box-shadow: 0 6px 16px rgba(15, 23, 42, 0.12) !important;
    }

    /* 单选组：占满列宽，四个框彼此一致（与性别列宽对齐） */
    [data-testid="stRadio"] {
        width: 100% !important;
    }
    [data-testid="stRadio"] div[role="radiogroup"] {
        width: 100% !important;
        max-width: 100% !important;
        box-sizing: border-box !important;
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 8px !important;
        padding: 8px 12px !important;
        box-shadow: none !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"] > div {
        border: 1px solid #cbd5e1 !important;
        border-radius: 12px !important;
        background-color: rgba(255, 255, 255, 0.98) !important;
        box-shadow: none !important;
    }

    html, body, p, div, span { font-size: 16px !important; }

    h1 { font-size: 2.8rem !important; font-weight: 900 !important; letter-spacing: -0.02em !important; }
    h2 { font-size: 2.2rem !important; font-weight: 800 !important; letter-spacing: -0.02em !important; }
    h3 { font-size: 1.8rem !important; font-weight: 700 !important; }

    /* KPI：白底 + 左侧强调条 */
    .metric-card {
        background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
        color: #0f172a;
        padding: 22px 20px 22px 24px;
        border-radius: 14px;
        text-align: left;
        font-size: 1.05rem;
        border: 1px solid #e2e8f0;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05), 0 8px 24px rgba(15, 23, 42, 0.06);
        border-left: 4px solid #6366f1;
        transition: transform 0.28s ease, box-shadow 0.28s ease, border-color 0.28s ease;
    }
    .metric-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.12), 0 16px 40px rgba(15, 23, 42, 0.08);
        border-color: #c7d2fe;
    }
    .metric-value {
        font-size: 2.35rem;
        font-weight: 800;
        margin: 8px 0 0 0;
        color: #0f172a;
        letter-spacing: -0.03em;
    }
    .metric-label {
        font-size: 0.82rem;
        color: #64748b;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }

    .user-profile-summary {
        border-radius: 14px;
        padding: 20px 22px;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        transition: transform 0.25s ease, box-shadow 0.25s ease;
        margin-bottom: 12px;
    }
    .user-profile-summary:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 28px rgba(15, 23, 42, 0.08);
    }
    .user-profile-summary .up-row {
        display: flex; flex-wrap: wrap; gap: 14px 28px;
    }
    .user-profile-summary .up-label { color: #6366f1; font-weight: 700; margin-right: 6px; }

    .risk-dashboard-hero {
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, #1e1b4b 0%, #312e81 42%, #4338ca 100%);
        color: #f8fafc;
        padding: 26px 28px;
        border-radius: 16px;
        margin-bottom: 20px;
        text-align: center;
        border: 1px solid rgba(165, 180, 252, 0.35);
        box-shadow: 0 12px 40px rgba(49, 46, 129, 0.35), inset 0 1px 0 rgba(255,255,255,0.08);
        transition: transform 0.35s ease, box-shadow 0.35s ease;
    }
    .risk-dashboard-hero:hover {
        transform: translateY(-3px);
        box-shadow: 0 20px 50px rgba(67, 56, 202, 0.4), inset 0 1px 0 rgba(255,255,255,0.1);
    }

    </style>
""", unsafe_allow_html=True)

_card_css_path = Path(__file__).resolve().parent / "style.css"
if _card_css_path.exists():
    st.markdown(f"<style>{_card_css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

LEVELS_ORDER = ["正常健康", "轻度风险", "中度风险", "重度认知受损"]

# 科技感 · 低饱和蓝紫（饼图 / 柱状图 / 标签同源）
TECH_COLOR_MAP = {
    "正常健康": "#B4C2FF",
    "轻度风险": "#9BA8F2",
    "中度风险": "#8688D8",
    "重度认知受损": "#6E6BBF",
}

RISK_TAG_THEME = {
    "正常健康": ("rgba(180, 198, 255, 0.5)", "#312e81"),
    "轻度风险": ("rgba(157, 169, 242, 0.52)", "#312e81"),
    "中度风险": ("rgba(134, 136, 216, 0.5)", "#1e1b4b"),
    "重度认知受损": ("rgba(110, 107, 191, 0.58)", "#f8fafc"),
}


def _user_risk_history_line_fig(df: pd.DataFrame) -> go.Figure:
    cat_order = list(LEVELS_ORDER)
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["时间"],
            y=df["risk_evaluation"],
            mode="lines+markers",
            line=dict(color="#4f46e5", width=3.5, shape="linear"),
            marker=dict(size=15, color="#4f46e5", line=dict(width=2.5, color="#ffffff")),
            hovertemplate="%{x}<br>%{y}<extra></extra>",
        )
    )
    fig.update_layout(
        title=dict(
            text="认知健康风险变化趋势",
            font=dict(size=22, color="#0f172a"),
            x=0.02,
            xanchor="left",
        ),
        font=dict(size=17, color="#334155"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#f1f5f9",
        margin=dict(l=72, r=36, t=72, b=56),
        xaxis=dict(
            title=dict(text="评估时间", font=dict(size=17, color="#475569")),
            gridcolor="rgba(148,163,184,0.45)",
            zeroline=False,
            showline=True,
            linewidth=1,
            linecolor="#cbd5e1",
            tickfont=dict(size=16),
        ),
        yaxis=dict(
            title=dict(text="认知评级", font=dict(size=17, color="#475569")),
            categoryorder="array",
            categoryarray=cat_order,
            gridcolor="rgba(148,163,184,0.28)",
            tickfont=dict(size=16),
        ),
        hovermode="x unified",
        showlegend=False,
    )
    return fig


def _user_risk_history_pie_fig(df: pd.DataFrame) -> go.Figure | None:
    counts = df["risk_evaluation"].value_counts()
    labels: list[str] = []
    values: list[int] = []
    colors: list[str] = []
    for lv in LEVELS_ORDER:
        n = int(counts.get(lv, 0))
        if n <= 0:
            continue
        labels.append(lv)
        values.append(n)
        colors.append(TECH_COLOR_MAP.get(lv, "#94a3b8"))
    if not values:
        return None
    total = sum(values)
    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.58,
                marker=dict(colors=colors, line=dict(color="#ffffff", width=2)),
                textinfo="percent",
                textposition="inside",
                textfont=dict(size=17, color="#1e293b"),
                insidetextorientation="horizontal",
                hovertemplate="%{label}<br>%{value} 次（%{percent}）<extra></extra>",
                sort=False,
            )
        ]
    )
    fig.update_layout(
        title=dict(
            text="风险等级分布",
            font=dict(size=20, color="#0f172a"),
            x=0.02,
            xanchor="left",
        ),
        font=dict(size=16, color="#475569"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=64, b=40, l=40, r=40),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.06,
            x=0.5,
            xanchor="center",
            font=dict(size=15),
        ),
        showlegend=True,
        annotations=[
            dict(
                text=f"合计<br><span style='font-size:22px;font-weight:700'>{total}</span><span style='font-size:14px'> 次</span>",
                x=0.5,
                y=0.5,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(size=14, color="#64748b"),
            )
        ],
    )
    return fig


def _fmt_scalar(v) -> str:
    if v is None:
        return "—"
    try:
        if isinstance(v, float) and pd.isna(v):
            return "—"
    except TypeError:
        pass
    try:
        return f"{float(v):g}"
    except (TypeError, ValueError):
        return str(v)


def _fmt_dependency_level(v) -> str:
    """dependency：0/1（独立 / 需协助）。"""
    if v is None:
        return "—"
    try:
        if isinstance(v, float) and pd.isna(v):
            return "—"
    except TypeError:
        pass
    try:
        return "是（需协助）" if float(v) >= 0.5 else "否（独立）"
    except (TypeError, ValueError):
        return "—"


def _fmt_yes_no_num(v, yes="是", no="否") -> str:
    if v is None:
        return "—"
    try:
        if isinstance(v, float) and pd.isna(v):
            return "—"
    except TypeError:
        pass
    try:
        return yes if float(v) >= 0.5 else no
    except (TypeError, ValueError):
        return "—"


def _fmt_gender(v) -> str:
    if v is None:
        return "—"
    try:
        if isinstance(v, float) and pd.isna(v):
            return "—"
    except TypeError:
        pass
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "—"
    if x == 1.0:
        return "男"
    if x == 2.0:
        return "女"
    return _fmt_scalar(v)


def _fmt_rural(v) -> str:
    if v is None:
        return "—"
    try:
        if isinstance(v, float) and pd.isna(v):
            return "—"
    except TypeError:
        pass
    try:
        return "农村" if float(v) >= 0.5 else "城镇"
    except (TypeError, ValueError):
        return "—"


def _fmt_freq_0_3(v) -> str:
    if v is None:
        return "—"
    try:
        if isinstance(v, float) and pd.isna(v):
            return "—"
    except TypeError:
        pass
    try:
        i = int(round(float(v)))
    except (TypeError, ValueError):
        return "—"
    return {0: "从不", 1: "偶尔", 2: "经常", 3: "总是"}.get(i, str(i))


def _fmt_srh(v) -> str:
    if v is None:
        return "—"
    try:
        if isinstance(v, float) and pd.isna(v):
            return "—"
    except TypeError:
        pass
    try:
        i = int(round(float(v)))
    except (TypeError, ValueError):
        return "—"
    return {
        1: "非常好",
        2: "比较好",
        3: "一般",
        4: "比较差",
        5: "非常差",
    }.get(i, str(i))


def _fmt_slfmem(v) -> str:
    if v is None:
        return "—"
    try:
        if isinstance(v, float) and pd.isna(v):
            return "—"
    except TypeError:
        pass
    try:
        i = int(round(float(v)))
    except (TypeError, ValueError):
        return "—"
    return {
        1: "非常好",
        2: "比较好",
        3: "一般",
        4: "比较差",
        5: "很糟糕",
    }.get(i, str(i))


PSY_FEATURE_LABELS = [
    ("goingl", "我觉得无法继续生活"),
    ("mindtsl", "难以集中注意力"),
    ("whappyl", "我感到快乐（正向题）"),
    ("depresl", "我感到抑郁"),
    ("fearll", "我感到恐惧"),
    ("sleeprl", "我睡眠不安"),
    ("botherl", "我因小事烦恼"),
    ("fhopel", "我对未来抱有希望（正向题）"),
    ("flonel", "我感到孤独"),
    ("effortl", "我做事很费劲"),
]


def _pair_blocks(snapshot: dict) -> tuple:
    s = snapshot or {}
    ey_raw = _fmt_scalar(s.get("education_years"))
    ey_disp = ey_raw + " 年" if ey_raw != "—" else "—"
    basic = [
        ("年龄", _fmt_scalar(s.get("age"))),
        ("性别", _fmt_gender(s.get("ragender"))),
        ("受教育年限", ey_disp),
        ("省份", (s.get("province") or "").strip() or "—"),
        ("城市", (s.get("city") or "").strip() or "—"),
        ("户口", _fmt_rural(s.get("rural2"))),
        ("退休", _fmt_yes_no_num(s.get("retire"))),
        ("城镇职工医保", _fmt_yes_no_num(s.get("ea001s1"), yes="有", no="无")),
    ]
    habit = [
        ("自评身体健康", _fmt_srh(s.get("srh"))),
        ("业余爱好", _fmt_yes_no_num(s.get("hobby"), yes="有", no="无")),
        ("生活满意度 z 分", _fmt_scalar(s.get("satlifez"))),
    ]
    mental = [(lab, _fmt_freq_0_3(s.get(key))) for key, lab in PSY_FEATURE_LABELS]
    mental.append(("CES-D10 总分", _fmt_scalar(s.get("cesd10"))))
    body = [
        ("自评记忆力", _fmt_slfmem(s.get("slfmem"))),
        ("功能依赖性", _fmt_dependency_level(s.get("dependency"))),
        ("关节或手腕疼痛", _fmt_yes_no_num(s.get("da042s4"))),
    ]
    return basic, habit, mental, body


def _render_metric_grid(pairs: list, cols_n: int = 3) -> None:
    if not pairs:
        st.caption("—")
        return
    cols = st.columns(cols_n)
    for i, (lab, val) in enumerate(pairs):
        with cols[i % cols_n]:
            st.markdown(
                f"<span style='font-size:0.78rem;color:#64748b;font-weight:600;'>{lab}</span>"
                f"<div style='font-size:1rem;color:#0f172a;font-weight:600;margin-top:2px;'>{val}</div>",
                unsafe_allow_html=True,
            )


@st.dialog("全维认知画像")
def _admin_cognitive_portrait_dialog(payload: dict) -> None:
    name = payload.get("姓名") or payload.get("用户名") or "客户"
    st.markdown(f"### {name} 的全维认知画像")
    rk = payload.get("风险等级") or "—"
    ces = payload.get("CES-D10")
    conf = payload.get("模型置信度(%)")
    ces_s = (
        f"{float(ces):.1f}"
        if ces is not None and not (isinstance(ces, float) and pd.isna(ces))
        else "—"
    )
    conf_s = (
        f"{float(conf):.1f}"
        if conf is not None and not (isinstance(conf, float) and pd.isna(conf))
        else "—"
    )
    st.caption(f"当前最新评估 · {rk} · CES-D10 {ces_s} · 模型置信度 {conf_s}%")

    snap = payload.get("feature_snapshot") or {}
    basic, habit, mental, body = _pair_blocks(snap)

    st.divider()
    st.markdown("##### 基础信息")
    _render_metric_grid(basic, 3)
    st.markdown("##### 生活习惯")
    _render_metric_grid(habit, 3)
    st.markdown("##### 心理健康（过去一周）")
    _render_metric_grid(mental, 2)
    st.markdown("##### 身体机能与自评")
    _render_metric_grid(body, 3)

    st.divider()
    st.markdown("##### AI（Coze）针对性干预方案")
    advice = (payload.get("干预建议") or "").strip()
    if advice:
        st.markdown(advice)
    else:
        st.caption("暂无保存的 Coze 干预文本（请确认评估时已成功写入 ai_analysis）")

    if st.button("关闭", use_container_width=True, key="admin_portrait_close_btn"):
        st.session_state.pop("admin_portrait_payload", None)
        st.rerun()


def _parse_step1_age_edu() -> tuple[bool, str]:
    """将第 1 步年龄、受教育年限文本框解析为整数并写入 session_state。"""
    raw_a = str(st.session_state.get("wizard_step1_age", "")).strip()
    raw_e = str(st.session_state.get("wizard_step1_edu", "")).strip()
    if not raw_a:
        return False, "请填写年龄。"
    if not raw_e:
        return False, "请填写受教育年限。"
    try:
        age = int(raw_a)
    except ValueError:
        return False, "年龄请输入整数（40～120）。"
    try:
        edu = int(raw_e)
    except ValueError:
        return False, "受教育年限请输入整数（0～25）。"
    if age < 40 or age > 120:
        return False, "年龄需在 40～120 之间。"
    if edu < 0 or edu > 25:
        return False, "受教育年限需在 0～25 之间。"
    st.session_state.f_age = age
    st.session_state.f_edu = edu
    return True, ""


def _logout_reset_session_state() -> None:
    """清空 Streamlit 会话状态，防止同一标签页换账号登录后泄露上一用户的表单与界面状态。"""
    st.session_state.clear()


def _admin_confidence_pct(level: str, probs: list) -> float | None:
    if not probs or level not in LEVELS_ORDER:
        return None
    i = LEVELS_ORDER.index(level)
    if i >= len(probs):
        return None
    return round(float(probs[i]) * 100.0, 1)


def _render_admin_customer_cards(rows: list, snapshots_by_user: dict) -> None:
    for rec in rows:
        uname = rec.get("用户名") or ""
        cid = rec.get("客户ID")
        btn_key = f"admin_portrait_open_{cid}_{uname}" if cid is not None else f"admin_portrait_open_{uname}"
        name = rec.get("姓名") or uname
        rk = rec.get("风险等级") or "—"
        ces = rec.get("CES-D10")
        conf = rec.get("模型置信度(%)")
        ces_s = (
            f"{float(ces):.1f}"
            if ces is not None and not (isinstance(ces, float) and pd.isna(ces))
            else "—"
        )
        conf_s = (
            f"{float(conf):.1f}"
            if conf is not None and not (isinstance(conf, float) and pd.isna(conf))
            else "—"
        )

        bg, fg = RISK_TAG_THEME.get(rk, ("rgba(148, 163, 184, 0.35)", "#0f172a"))
        tag_html = f"<span class='risk-tag' style='background:{bg};color:{fg};'>{rk}</span>"
        st.markdown(
            f"<div class='card'><div class='card-head'>"
            f"<span class='card-name'>{name}</span>{tag_html}</div>"
            f"<div class='card-scoreline'>核心评分 · CES-D10：<strong>{ces_s}</strong>"
            f"&nbsp;&nbsp;|&nbsp;&nbsp;模型置信度：<strong>{conf_s}%</strong>"
            f"&nbsp;&nbsp;|&nbsp;&nbsp;@{uname}</div></div>",
            unsafe_allow_html=True,
        )
        if st.button("查看完整画像", key=btn_key, use_container_width=True):
            st.session_state["admin_portrait_payload"] = {
                **rec,
                "feature_snapshot": snapshots_by_user.get(uname) or {},
            }

    if st.session_state.get("admin_portrait_payload"):
        _admin_cognitive_portrait_dialog(st.session_state["admin_portrait_payload"])


# ==========================================
# 状态初始化
# ==========================================
if "token" not in st.session_state:
    st.session_state.token = None
if "username" not in st.session_state:
    st.session_state.username = None
if "user_role" not in st.session_state:
    st.session_state.user_role = None  # "admin" 或 "user"

# 用户端状态
if "step" not in st.session_state:
    st.session_state.step = 1
if "eval_result" not in st.session_state:
    st.session_state.eval_result = None
if "need_scroll" not in st.session_state:
    st.session_state.need_scroll = False
if "user_profile" not in st.session_state:
    st.session_state.user_profile = None
if "show_profile_edit" not in st.session_state:
    st.session_state.show_profile_edit = False

# 兼容旧版会话（生活满意度下拉 / 依赖勾选 / 旧版 0–3 依赖滑块）
if "f_sat" in st.session_state:
    if "f_satlifez" not in st.session_state:
        try:
            st.session_state.f_satlifez = float(str(st.session_state["f_sat"]).split()[0])
        except (ValueError, IndexError, AttributeError):
            st.session_state.f_satlifez = 0.0
    del st.session_state["f_sat"]
if "f_dep" in st.session_state:
    if "f_need_dependency_help" not in st.session_state:
        st.session_state.f_need_dependency_help = bool(st.session_state["f_dep"])
    del st.session_state["f_dep"]
if "f_dep_level" in st.session_state:
    if "f_need_dependency_help" not in st.session_state:
        st.session_state.f_need_dependency_help = bool(float(st.session_state["f_dep_level"]) > 0)
    del st.session_state["f_dep_level"]

# 表单默认值初始化（用户端）
user_form_defaults = {
    "f_age": 65, "f_gender": "男", "f_edu": 9, "f_retire": "是",
    "f_prov": "陕西省", "f_city": "西安市", "f_rural": "城镇", "f_med": "有",
    "f_srh": "2-比较好", "f_slfmem": "2-比较好",
    "f_satlifez": 0.0,
    "f_need_dependency_help": False,
    "f_hobby": False, "f_pain": False,
}

for key, default_val in user_form_defaults.items():
    if key not in st.session_state:
        st.session_state[key] = default_val

psy_keys = ["goingl", "mindtsl", "whappyl", "depresl", "fearll", "sleeprl", "botherl", "fhopel", "flonel", "effortl"]
for k in psy_keys:
    if f"f_{k}" not in st.session_state:
        st.session_state[f"f_{k}"] = "3-总是" if k in ["whappyl", "fhopel"] else "0-从不"


# ==========================================
# 侧边栏：统一登录（管理员由账号角色自动进入后台）
# ==========================================
with st.sidebar:
    st.title("登录")
    
    if not st.session_state.token:
        auth_mode = st.radio("请选择：", ["登录", "免费注册"], horizontal=True)
        st.markdown("---")
        if auth_mode == "登录":
            l_user = st.text_input("账号")
            l_pwd = st.text_input("密码", type="password")
            if st.button("进入平台", type="primary", use_container_width=True):
                res = requests.post(f"{API_BASE_URL}/token", data={"username": l_user, "password": l_pwd})
                if res.status_code == 200:
                    data = res.json()
                    st.session_state.token = data.get("access_token")
                    st.session_state.username = l_user
                    st.session_state.user_role = data.get("role", "user")
                    st.session_state.user_profile = None
                    st.success("登录成功")
                    st.rerun()
                else:
                    st.error("账号或密码错误")
        else:
            r_user = st.text_input("设置账号名")
            r_pwd = st.text_input("设置密码", type="password")
            r_real = st.text_input("真实姓名（选填）")
            r_phone = st.text_input("联系电话（选填）")
            if st.button("创建账户", use_container_width=True):
                res = requests.post(f"{API_BASE_URL}/register", json={
                    "username": r_user,
                    "password": r_pwd,
                    "real_name": (r_real or "").strip() or None,
                    "phone": (r_phone or "").strip() or None,
                })
                if res.status_code == 200:
                    st.success("注册成功，请切换到登录")
                else:
                    st.error("注册失败，可能账号已存在")
        with st.expander("内置管理员演示账号"):
            st.caption("用户名 `admin` · 密码 `admin123`（生产环境请修改）")
    
    else:
        role_label = "管理员" if st.session_state.user_role == "admin" else "用户"
        st.success(f"**{st.session_state.username}**（{role_label}）")
        st.markdown("---")
        if st.button("安全退出", use_container_width=True):
            _logout_reset_session_state()
            st.rerun()

# 适老化：引导页 + 侧边栏登录 + 普通用户（管理员界面保持默认字号）
if not st.session_state.token or st.session_state.get("user_role") == "user":
    st.markdown(USER_ELDERLY_CSS, unsafe_allow_html=True)


# ==========================================
# 主工作区：根据身份显示不同内容
# ==========================================

if not st.session_state.token:
    # 未登录显示欢迎页
    st.title("认知健康综合管理平台")
    
    st.info("**免责声明**：本平台提供的所有评估、分析和建议仅供参考，不构成医疗诊断或治疗方案。如您有任何健康问题，请咨询专业医疗机构。")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        ### 普通用户
        
        **功能**：
        - 15 维精准评估
        - 健康档案追踪
        - AI 干预建议
        
        **操作**：在左侧注册或登录（可选填姓名与电话，便于后台展示）。
        """)
    
    with col2:
        st.markdown("""
        ### 管理员
        
        **功能**：
        - 客户列表管理
        - 风险数据看板
        - 高风险预警
        
        **操作**：使用内置管理员账号登录后自动进入数据中心。
        """)

elif st.session_state.user_role == "user":
    # ==========================================
    # 用户端：老年人自助评估
    # ==========================================
    st.title("我的智能健康中心")
    
    if st.session_state.user_profile is None and st.session_state.token:
        pr = requests.get(
            f"{API_BASE_URL}/profile",
            headers={"Authorization": f"Bearer {st.session_state.token}"}
        )
        if pr.status_code == 200:
            st.session_state.user_profile = pr.json()
    
    st.markdown("### 个人信息")
    if st.session_state.user_profile:
        p = st.session_state.user_profile
        dn = p.get("real_name") or "（未填写）"
        dp = p.get("phone") or "（未填写）"
        st.markdown(f"""
        <div class="user-profile-summary">
            <div class="up-row">
                <span><span class="up-label">登录账号</span>{p.get('username', '')}</span>
                <span><span class="up-label">真实姓名</span>{dn}</span>
                <span><span class="up-label">联系电话</span>{dp}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        with st.expander("编辑个人信息", expanded=st.session_state.show_profile_edit):
            e1, e2 = st.columns(2)
            with e1:
                nr = st.text_input("真实姓名", value=p.get("real_name") or "", key="app_prof_name")
            with e2:
                np = st.text_input("联系电话", value=p.get("phone") or "", key="app_prof_phone")
            s1, s2 = st.columns(2)
            with s1:
                if st.button("保存", type="primary", use_container_width=True, key="app_prof_save"):
                    ur = requests.put(
                        f"{API_BASE_URL}/profile/update",
                        json={"real_name": nr.strip() or None, "phone": np.strip() or None},
                        headers={"Authorization": f"Bearer {st.session_state.token}"}
                    )
                    if ur.status_code == 200:
                        st.session_state.user_profile["real_name"] = nr.strip() or None
                        st.session_state.user_profile["phone"] = np.strip() or None
                        st.session_state.show_profile_edit = False
                        st.rerun()
                    else:
                        st.error("更新失败")
            with s2:
                if st.button("收起", use_container_width=True, key="app_prof_close"):
                    st.session_state.show_profile_edit = False
                    st.rerun()
    else:
        st.caption("加载个人信息…")
    
    st.divider()
    
    tab_eval, tab_dash = st.tabs(["智能认知评估", "动态健康追踪"])
    
    with tab_eval:
        if st.session_state.get("need_scroll", False):
            components.html(
                """
                <script>
                    const parentDoc = window.parent.document;
                    const scrollContainers = [
                        parentDoc.querySelector('[data-testid="stAppViewContainer"]'),
                        parentDoc.querySelector('.main'),
                        parentDoc.documentElement,
                        parentDoc.body
                    ];
                    scrollContainers.forEach(container => {
                        if (container) {
                            container.scrollTo({ top: 0, behavior: 'smooth' });
                        }
                    });
                </script>
                """,
                height=0
            )
            st.session_state.need_scroll = False
        
        if st.session_state.step <= 3:
            st.info("请根据您的真实情况作答，我们将分 3 步为您完成认知健康评估。")
            st.progress(st.session_state.step / 3, text=f"当前进度：第 {st.session_state.step} 步 / 共 3 步")
            st.markdown("<br>", unsafe_allow_html=True)
        
        def next_step():
            st.session_state.step += 1
            st.session_state.need_scroll = True
        
        def prev_step():
            st.session_state.step -= 1
            st.session_state.need_scroll = True
        
        with st.container(border=True):
            # ================= 第一页：基本信息 =================
            if st.session_state.step == 1:
                st.subheader("第 1 步：您的基本信息")
                if "wizard_step1_age" not in st.session_state:
                    st.session_state.wizard_step1_age = str(int(st.session_state.f_age))
                if "wizard_step1_edu" not in st.session_state:
                    st.session_state.wizard_step1_edu = str(int(st.session_state.f_edu))

                # 年龄 / 受教育年限：文本输入（与加减步进器样式统一）
                n1, n2 = st.columns(2)
                with n1:
                    st.text_input(
                        "您的年龄",
                        key="wizard_step1_age",
                        help="请输入 40～120 之间的整数",
                    )
                with n2:
                    st.text_input(
                        "受教育年限 (年)",
                        key="wizard_step1_edu",
                        help="请输入 0～25 之间的整数",
                    )

                t1, t2 = st.columns(2)
                with t1:
                    st.session_state.f_prov = st.text_input("所在省份", value=st.session_state.f_prov)
                with t2:
                    st.session_state.f_city = st.text_input("所在城市", value=st.session_state.f_city)

                r1, r2 = st.columns(2)
                gender_opts = ["男", "女"]
                with r1:
                    st.session_state.f_gender = st.radio(
                        "您的性别", gender_opts,
                        index=gender_opts.index(st.session_state.f_gender),
                        horizontal=True,
                    )
                retire_opts = ["是", "否"]
                with r2:
                    st.session_state.f_retire = st.radio(
                        "是否已退休", retire_opts,
                        index=retire_opts.index(st.session_state.f_retire),
                        horizontal=True,
                    )

                r3, r4 = st.columns(2)
                rural_opts = ["城镇", "农村"]
                with r3:
                    st.session_state.f_rural = st.radio(
                        "户口类型", rural_opts,
                        index=rural_opts.index(st.session_state.f_rural),
                        horizontal=True,
                    )
                med_opts = ["有", "无"]
                with r4:
                    st.session_state.f_med = st.radio(
                        "有无职工医保", med_opts,
                        index=med_opts.index(st.session_state.f_med),
                        horizontal=True,
                    )
                
                st.markdown("---")
                if st.button("下一步：生活状态", type="primary", use_container_width=True):
                    ok, err = _parse_step1_age_edu()
                    if ok:
                        next_step()
                        st.rerun()
                    else:
                        st.error(err)
            
            # ================= 第二页：生活与健康 =================
            elif st.session_state.step == 2:
                st.subheader("第 2 步：生活与健康状态")
                
                srh_opts = ["1-非常好", "2-比较好", "3-一般", "4-比较差", "5-非常差"]
                st.session_state.f_srh = st.radio("您觉得最近身体健康吗？", srh_opts,
                                                  index=srh_opts.index(st.session_state.f_srh), horizontal=True)
                
                slfmem_opts = ["1-非常好", "2-比较好", "3-一般", "4-比较差", "5-很糟糕"]
                st.session_state.f_slfmem = st.radio("您觉得自己的记忆力怎么样？", slfmem_opts,
                                                     index=slfmem_opts.index(st.session_state.f_slfmem),
                                                     horizontal=True)
                
                _sat = float(st.session_state.f_satlifez)
                _sat = max(-3.0, min(3.0, _sat))
                st.caption("−3（非常不满意）～ +3（非常满意）")
                st.session_state.f_satlifez = st.slider(
                    "您对目前的生活满意吗？（生活满意度 z 分）",
                    min_value=-3.0,
                    max_value=3.0,
                    value=_sat,
                    step=0.1,
                )
                
                st.markdown("<br>", unsafe_allow_html=True)
                st.session_state.f_hobby = st.checkbox("我有业余爱好 (如跳舞、下棋等)", value=st.session_state.f_hobby,help="勾选表示有爱好，系统将记录为 1；否则为 0。",)
                st.session_state.f_need_dependency_help = st.checkbox(
                    "我的日常活动需要他人协助（如穿衣、吃饭）",
                    value=st.session_state.f_need_dependency_help,
                    help="勾选表示存在功能依赖，系统将记录为 1；否则为 0。",
                )
                st.session_state.f_pain = st.checkbox("我有关节或手腕疼痛的困扰", value=st.session_state.f_pain,help="勾选表示存在困扰，系统将记录为 1；否则为 0。",)
                
                st.markdown("---")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("返回修改", use_container_width=True):
                        prev_step()
                        st.rerun()
                with col2:
                    if st.button("下一步：心理状况", type="primary", use_container_width=True):
                        next_step()
                        st.rerun()
            
            # ================= 第三页：心理量表与提交 =================
            elif st.session_state.step == 3:
                st.subheader("第 3 步：心理健康量表（过去一周）")
                st.caption("请根据过去一周的实际情况，选择相应的发生频率。")
                
                labels = ["我觉得无法继续生活", "我难以集中注意力", "我感到快乐 (正向)", "我感到抑郁", "我感到恐惧",
                          "我睡眠不安", "我因小事烦恼", "我对未来抱有希望 (正向)", "我感到孤独", "我做事很费劲"]
                psy_opts = ["0-从不", "1-偶尔", "2-经常", "3-总是"]
                
                for i in range(0, 10, 2):
                    c1, c2 = st.columns(2)
                    idx1, idx2 = i, i + 1
                    k1, k2 = psy_keys[idx1], psy_keys[idx2]
                    
                    st.session_state[f"f_{k1}"] = c1.selectbox(labels[idx1], psy_opts,
                                                               index=psy_opts.index(st.session_state[f"f_{k1}"]))
                    if idx2 < 10:
                        st.session_state[f"f_{k2}"] = c2.selectbox(labels[idx2], psy_opts,
                                                                   index=psy_opts.index(st.session_state[f"f_{k2}"]))
                
                st.markdown("---")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("返回修改", use_container_width=True):
                        prev_step()
                        st.rerun()
                with col2:
                    is_submitted = st.button("提交并生成专属报告", type="primary", use_container_width=True)
                
                if is_submitted:
                    payload = {
                        "age": float(st.session_state.f_age),
                        "ragender": 1.0 if st.session_state.f_gender == "男" else 2.0,
                        "education_years": float(st.session_state.f_edu),
                        "city": st.session_state.f_city,
                        "province": st.session_state.f_prov,
                        "rural2": 0.0 if st.session_state.f_rural == "城镇" else 1.0,
                        "retire": 1.0 if st.session_state.f_retire == "是" else 0.0,
                        "ea001s1": 1.0 if st.session_state.f_med == "有" else 0.0,
                        "srh": float(st.session_state.f_srh.split("-")[0]),
                        "slfmem": float(st.session_state.f_slfmem.split("-")[0]),
                        "satlifez": float(st.session_state.f_satlifez),
                        "hobby": 1.0 if st.session_state.f_hobby else 0.0,
                        "dependency": 1.0 if st.session_state.f_need_dependency_help else 0.0,
                        "da042s4": 1.0 if st.session_state.f_pain else 0.0,
                    }
                    for k in psy_keys:
                        payload[k] = float(st.session_state[f"f_{k}"].split("-")[0])
                    
                    with st.spinner("正在处理您的数据..."):
                        res = requests.post(f"{API_BASE_URL}/predict_risk", json=payload,
                                            headers={"Authorization": f"Bearer {st.session_state.token}"})
                        if res.status_code == 200:
                            st.session_state.eval_result = res.json()
                            st.session_state.step = 4
                            st.rerun()
                        else:
                            st.error("分析失败，请检查网络或后端状态。")
            
            # ================= 第四页：报告展示 =================
            elif st.session_state.step == 4:
                result = st.session_state.eval_result
                st.success("评估完成，结果已存入您的动态健康档案。")
                
                st.markdown(
                    '<div style="text-align: center; font-size: 2.85rem; font-weight: bold; color: #2c3e50; line-height:1.25;">认知健康专属评估报告</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div style="text-align: center; font-size: 2.35rem; color: #d90429; margin: 22px 0; line-height:1.3;">【{result.get("risk_evaluation")}】</div>',
                    unsafe_allow_html=True,
                )
                st.markdown("---")
                
                if "ai_analysis" in result:
                    st.markdown("### 基于医学知识库的专家干预建议")
                    st.info(result.get("ai_analysis"))
                
                st.markdown("<br>", unsafe_allow_html=True)
                
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M')
                report_txt = f"""========================================
【认知健康综合管理平台 - 专属评估报告】
========================================
评估时间：{current_time}
评估结论：【{result.get('risk_evaluation')}】

----------------------------------------
【专家干预方案】
{result.get('ai_analysis')}

----------------------------------------
*此报告由 AI 认知健康综合管理平台生成。
========================================"""
                
                st.markdown("##### 报告保存与下载")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("完成 / 返回重新评估", use_container_width=True):
                        st.session_state.step = 1
                        st.session_state.eval_result = None
                        st.session_state.pop("wizard_step1_age", None)
                        st.session_state.pop("wizard_step1_edu", None)
                        st.rerun()
                with col2:
                    st.download_button(
                        label="下载完整报告",
                        data=report_txt,
                        file_name=f"评估报告_{datetime.now().strftime('%Y%m%d')}.txt",
                        mime="text/plain",
                        use_container_width=True,
                        type="primary"
                    )
    
    with tab_dash:
        st.subheader("您的健康评估历史")
        res = requests.get(f"{API_BASE_URL}/get_history",
                           headers={"Authorization": f"Bearer {st.session_state.token}"})
        
        if res.status_code == 200:
            history_data = res.json()
            if not history_data:
                st.info("您还没有进行过健康评估，快去第一页测一次吧！")
            else:
                df = pd.DataFrame(history_data)
                
                if 'created_at' in df.columns:
                    df['created_at'] = pd.to_datetime(df['created_at']) + pd.Timedelta(hours=8)
                    df = df.sort_values('created_at')
                    df['时间'] = df['created_at'].dt.strftime('%Y-%m-%d %H:%M')
                
                fig_line = _user_risk_history_line_fig(df)
                st.plotly_chart(fig_line, use_container_width=True)
                
                st.markdown("---")
                
                col_chart, col_table = st.columns([1, 1])
                
                with col_chart:
                    st.markdown("##### 风险等级分布")
                    fig_pie = _user_risk_history_pie_fig(df)
                    if fig_pie is not None:
                        st.plotly_chart(fig_pie, use_container_width=True)
                    else:
                        st.caption("暂无分布数据")
                
                with col_table:
                    st.markdown("##### 详细记录表")
                    display_df = df[['时间', 'risk_evaluation']].rename(
                        columns={'时间': '评估时间', 'risk_evaluation': '认知评级'}
                    )
                    display_df = display_df.iloc[::-1]
                    st.dataframe(display_df, use_container_width=True, hide_index=True)

elif st.session_state.user_role == "admin":
    # ==========================================
    # 管理端：保险公司数据管理
    # ==========================================
    st.title("📊 认知健康管理平台 - 数据中心")
    
    tab1, tab2, tab3 = st.tabs(["📋 客户列表", "📊 风险看板", "🚨 预警中心"])
    
    with tab1:
        st.subheader("所有客户信息")
        
        headers = {"Authorization": f"Bearer {st.session_state.token}"}
        res = requests.get(f"{API_BASE_URL}/admin/customers", headers=headers)
        
        if res.status_code == 200:
            customers = res.json()
            
            if not customers:
                st.info("暂无客户数据")
            else:
                df = pd.DataFrame(customers)
                
                df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')
                if 'latest_assessment' in df.columns:
                    df['latest_assessment'] = pd.to_datetime(df['latest_assessment']).dt.strftime('%Y-%m-%d %H:%M')
                
                df_display = df.rename(columns={
                    'username': '用户名',
                    'real_name': '真实姓名',
                    'phone': '联系电话',
                    'created_at': '注册时间',
                    'latest_assessment': '最新评估时间',
                    'latest_risk_level': '最新风险等级',
                    'total_assessments': '评估次数'
                })
                
                st.dataframe(df_display, use_container_width=True, hide_index=True)
                
                col1, col2 = st.columns([1, 3])
                with col1:
                    csv = df_display.to_csv(index=False).encode('utf-8-sig')
                    st.download_button(
                        label="📥 导出为 CSV",
                        data=csv,
                        file_name=f"customer_list_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
        else:
            st.error(f"获取客户列表失败: {res.status_code}")
    
    with tab2:
        # ---- 初始化选中状态 ----
        if "echarts_pie_selected" not in st.session_state:
            st.session_state["echarts_pie_selected"] = None

        st.markdown("""
        <div class="risk-dashboard-hero">
            <h2 style="margin:0;font-size:1.75rem;font-weight:900;">📊 全局风险分析看板</h2>
        </div>
        """, unsafe_allow_html=True)

        headers = {"Authorization": f"Bearer {st.session_state.token}"}
        res = requests.get(f"{API_BASE_URL}/admin/statistics/risk", headers=headers)

        if res.status_code == 200:
            stats = res.json()
            level_dist = stats.get('level_distribution', {})

            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">总客户数</div>
                    <div class="metric-value">{stats['total_customers']}</div>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">总评估次数</div>
                    <div class="metric-value">{stats['total_assessments']}</div>
                </div>
                """, unsafe_allow_html=True)
            with col3:
                avg_assessments = round(stats['total_assessments'] / stats['total_customers'], 2) if stats['total_customers'] > 0 else 0
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">人均评估次数</div>
                    <div class="metric-value">{avg_assessments}</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

            if level_dist:
                selected_risk = st.session_state.get("echarts_pie_selected")

                pie_data = [
                    {
                        "name": lv,
                        "value": level_dist.get(lv, 0),
                        "selected": lv == selected_risk,
                    }
                    for lv in LEVELS_ORDER
                ]
                pie_options = {
                    "backgroundColor": "transparent",
                    "tooltip": {"trigger": "item", "formatter": "{b}: {c} 人 ({d}%)"},
                    "legend": {"bottom": 0, "textStyle": {"fontSize": 13, "color": "#475569"}},
                    "series": [{
                        "name": "风险等级",
                        "type": "pie",
                        "radius": ["40%", "70%"],
                        "center": ["50%", "45%"],
                        "avoidLabelOverlap": True,
                        "itemStyle": {
                            "borderRadius": 8,
                            "borderColor": "#f1f5f9",
                            "borderWidth": 2,
                        },
                        "label": {
                            "show": True,
                            "formatter": "{b}\n{d}%",
                            "fontSize": 13,
                            "fontWeight": "bold",
                            "color": "#334155",
                        },
                        "emphasis": {
                            "label": {"show": True, "fontSize": 15, "fontWeight": "bold"},
                            "itemStyle": {
                                "shadowBlur": 24,
                                "shadowOffsetY": 6,
                                "shadowColor": "rgba(79, 70, 229, 0.25)",
                            },
                        },
                        "selectedMode": "single",
                        "selectedOffset": 14,
                        "data": pie_data,
                        "color": [TECH_COLOR_MAP[lv] for lv in LEVELS_ORDER],
                    }],
                }
                pie_events = {"click": "function(params) { return params.name; }"}

                col_chart1, col_chart2 = st.columns(2)

                with col_chart1:
                    st.markdown("##### 🥧 风险等级分布")
                    clicked_sector = st_echarts(
                        options=pie_options,
                        events=pie_events,
                        height="400px",
                        key="my_pie_chart",
                    )

                    actual_name = None
                    if clicked_sector:
                        if isinstance(clicked_sector, dict):
                            actual_name = clicked_sector.get("chart_event", clicked_sector.get("name"))
                        elif isinstance(clicked_sector, str):
                            actual_name = clicked_sector
                    if actual_name and actual_name in LEVELS_ORDER:
                        st.session_state["echarts_pie_selected"] = actual_name

                selected_risk = st.session_state.get("echarts_pie_selected")

                with col_chart2:
                    st.markdown("##### 📊 风险等级柱状图")
                    bar_items = []
                    for lv in LEVELS_ORDER:
                        op = 1.0 if not selected_risk or lv == selected_risk else 0.2
                        bar_items.append({
                            "value": level_dist.get(lv, 0),
                            "itemStyle": {
                                "color": TECH_COLOR_MAP.get(lv, "#94a3b8"),
                                "borderRadius": [10, 10, 0, 0],
                                "opacity": op,
                            },
                        })
                    bar_options = {
                        "backgroundColor": "transparent",
                        "tooltip": {"trigger": "axis"},
                        "grid": {"left": "3%", "right": "4%", "bottom": "3%", "containLabel": True},
                        "xAxis": {
                            "type": "category",
                            "data": LEVELS_ORDER,
                            "axisLabel": {"fontSize": 12, "fontWeight": "600", "color": "#475569"},
                            "axisLine": {"lineStyle": {"color": "#e2e8f0"}},
                        },
                        "yAxis": {
                            "type": "value",
                            "name": "人数",
                            "splitLine": {"lineStyle": {"color": "#f1f5f9"}},
                            "axisLabel": {"color": "#64748b"},
                        },
                        "series": [{
                            "type": "bar",
                            "data": bar_items,
                            "barMaxWidth": 48,
                            "label": {
                                "show": True,
                                "position": "top",
                                "fontSize": 13,
                                "fontWeight": "bold",
                                "color": "#334155",
                            },
                        }],
                    }
                    st_echarts(options=bar_options, height="400px", key="my_bar_chart")

                st.markdown("---")

                col_left, col_right = st.columns([3, 2])

                with col_left:
                    if selected_risk:
                        st.markdown(f"""
                        <h4 style="color:{TECH_COLOR_MAP.get(selected_risk, '#4338ca')};margin:0;">
                            🔍 已筛选：{selected_risk}（{level_dist.get(selected_risk, 0)} 人）
                        </h4>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown("##### 👥 客户风险总览 · 基于每位客户最新一次评估")

                with col_right:
                    if selected_risk:
                        if st.button("🔄 恢复全局总览", use_container_width=True):
                            st.session_state["echarts_pie_selected"] = None
                            st.rerun()

                dash_res = requests.get(
                    f"{API_BASE_URL}/admin/dashboard/latest-assessments",
                    headers=headers,
                )
                if dash_res.status_code != 200:
                    st.warning(f"无法加载最新评估明细（HTTP {dash_res.status_code}），卡片与画像可能不完整。")
                latest_rows = dash_res.json() if dash_res.status_code == 200 else []

                snapshots_by_user = {}
                detail_records = []
                for row in latest_rows:
                    rk = row.get("risk_level") or ""
                    if rk not in LEVELS_ORDER:
                        continue
                    uname = row.get("username") or ""
                    snapshots_by_user[uname] = row.get("feature_snapshot") or {}
                    probs = row.get("probabilities") or []
                    detail_records.append({
                        "客户ID": row.get("customer_id"),
                        "姓名": row.get("customer_name") or row.get("username") or "",
                        "用户名": uname,
                        "联系电话": row.get("customer_phone") or "",
                        "风险等级": rk,
                        "CES-D10": row.get("cesd10"),
                        "模型置信度(%)": _admin_confidence_pct(rk, probs),
                        "干预建议": (row.get("ai_analysis") or "").strip(),
                        "评估时间": row.get("created_at"),
                    })

                df_all = pd.DataFrame(detail_records)

                if df_all.empty:
                    st.info("暂无带评估记录的客户数据")
                else:
                    df_all = df_all.copy()
                    df_all["_ts"] = pd.to_datetime(df_all["评估时间"], errors="coerce")
                    df_all["评估时间"] = df_all["_ts"].dt.strftime("%Y-%m-%d %H:%M")
                    df_all = df_all.drop(columns=["_ts"])

                    if selected_risk:
                        filtered_df = df_all[df_all["风险等级"] == selected_risk].copy()
                        st.markdown(f"##### 📋 {selected_risk} · 客户卡片")
                        if filtered_df.empty:
                            st.info(f"暂无「{selected_risk}」等级的评估记录")
                        else:
                            _render_admin_customer_cards(
                                filtered_df.to_dict("records"),
                                snapshots_by_user,
                            )
                    else:
                        st.markdown("##### 👥 所有客户 · 卡片视图（最新评估）")
                        _render_admin_customer_cards(
                            df_all.to_dict("records"),
                            snapshots_by_user,
                        )
            else:
                st.info("暂无评估数据")
        else:
            st.error(f"获取统计数据失败: {res.status_code}")
    
    with tab3:
        st.subheader("高风险客户预警")
        
        risk_level = st.selectbox(
            "选择要查看的最低风险等级",
            ["正常健康", "轻度风险", "中度风险", "重度认知受损"],
            index=3,
            help="仅根据每位客户最新一次评估的认知等级判断；列出达到该等级及以上的客户（与风险看板「最新评估」口径一致）。",
        )
        
        headers = {"Authorization": f"Bearer {st.session_state.token}"}
        res = requests.get(
            f"{API_BASE_URL}/admin/alerts/high-risk-customers",
            params={"risk_level": risk_level},
            headers=headers
        )
        
        if res.status_code == 200:
            alerts = res.json()
            
            if not alerts:
                st.info(f"暂无 {risk_level} 及以上风险的客户")
            else:
                st.warning(f"⚠️ 发现 {len(alerts)} 位高风险客户需要关注")
                
                df_alerts = pd.DataFrame(alerts)
                df_alerts['assessment_date'] = pd.to_datetime(df_alerts['assessment_date']).dt.strftime('%Y-%m-%d %H:%M')
                
                df_alerts_display = df_alerts.rename(columns={
                    'customer_name': '客户姓名',
                    'customer_phone': '联系电话',
                    'risk_level': '风险等级',
                    'assessment_date': '评估时间',
                    'age': '年龄',
                    'province': '省份',
                    'city': '城市'
                })
                
                st.dataframe(df_alerts_display, use_container_width=True, hide_index=True)
                
                col1, col2 = st.columns([1, 3])
                with col1:
                    csv = df_alerts_display.to_csv(index=False).encode('utf-8-sig')
                    st.download_button(
                        label="📥 导出预警清单",
                        data=csv,
                        file_name=f"high_risk_alerts_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
        else:
            st.error(f"获取预警数据失败: {res.status_code}")
