import base64
import uuid
from pathlib import Path

import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"
BACKGROUND_IMAGE = Path(__file__).resolve().parent / "assets" / "background.jpg"

# ---------- 页面配置 ----------
st.set_page_config(
    page_title="🎃 万圣节重生系统",
    page_icon="💬",
    layout="centered",
)


@st.cache_data(show_spinner=False)
def build_background_css(image_path: str, image_mtime: float) -> str:
    """读取本地背景图并生成整页 CSS；按文件路径和修改时间缓存结果。"""
    path = Path(image_path)
    if not path.exists():
        return ""

    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"""
<style>
.stApp {{
    background-image:
        radial-gradient(circle at 12% 8%, rgba(255, 138, 0, 0.20), transparent 32%),
        radial-gradient(circle at 88% 18%, rgba(161, 72, 255, 0.22), transparent 40%),
        linear-gradient(rgba(20, 8, 28, 0.32), rgba(8, 3, 14, 0.58)),
        url("data:image/jpeg;base64,{encoded}");
    background-size: cover;
    background-position: center;
    background-repeat: no-repeat;
    background-attachment: fixed;
}}
.stApp::after {{
    content: "🎃";
    position: fixed;
    right: 28px;
    bottom: 22px;
    font-size: 2.3rem;
    opacity: 0.8;
    pointer-events: none;
    filter: drop-shadow(0 0 14px rgba(255, 120, 0, 0.65));
    z-index: 1;
}}
@keyframes halloweenGlow {{
    0%, 100% {{
        text-shadow: 0 0 10px rgba(255, 138, 0, 0.5), 0 2px 10px rgba(0, 0, 0, 0.7);
    }}
    50% {{
        text-shadow: 0 0 22px rgba(180, 90, 255, 0.6), 0 2px 10px rgba(0, 0, 0, 0.7);
    }}
}}
.stApp h1 {{
    color: #ffb347 !important;
    animation: halloweenGlow 3.5s ease-in-out infinite;
}}
[data-testid="stHeader"] {{
    background: transparent;
}}
[data-testid="stSidebar"] {{
    background: rgba(28, 10, 40, 0.58) !important;
    border-right: 1px solid rgba(255, 138, 0, 0.30);
    backdrop-filter: blur(12px);
}}
[data-testid="stSidebar"] > div,
[data-testid="stSidebarContent"] {{
    background: transparent !important;
}}
[data-testid="stSidebar"] h3 {{
    color: #ffb347 !important;
}}
[data-testid="stSidebar"] * {{
    color: #ffe9d6;
}}
[data-testid="stSidebar"] code {{
    background: rgba(62, 22, 82, 0.85) !important;
    color: #ffb347 !important;
    padding: 0.12rem 0.4rem;
    border-radius: 6px;
    font-size: 0.95em;
}}
[data-testid="stSidebar"] button {{
    background: rgba(48, 18, 64, 0.78) !important;
    border: 1px solid rgba(255, 138, 0, 0.40) !important;
    border-radius: 10px !important;
}}
[data-testid="stSidebar"] button:hover {{
    background: rgba(105, 38, 24, 0.88) !important;
    border-color: #ffb347 !important;
}}
[data-testid="stSidebar"] button * {{
    color: #ffe9d6 !important;
    fill: #ffe9d6 !important;
}}
[data-testid="stSidebar"] [data-testid="stAlertContainer"] {{
    background: rgba(38, 14, 54, 0.85) !important;
    border: 1px solid rgba(255, 138, 0, 0.40) !important;
    border-radius: 10px !important;
}}
[data-testid="stSidebar"] [data-testid="stAlertContainer"] *,
[data-testid="stSidebar"] [data-testid^="stAlertContent"] {{
    background: transparent !important;
    color: #ffe9d6 !important;
}}
[data-testid="stSidebar"] hr {{
    border-color: rgba(255, 138, 0, 0.28);
}}
.stApp h1, .stApp h3, .stApp p, .stApp .stMarkdown, .stApp .stCaption,
.stApp label, .stApp [data-testid="stMarkdownContainer"] {{
    color: #ffe9d6;
}}
[data-testid="stChatMessage"] {{
    background: rgba(32, 12, 46, 0.68);
    border: 1px solid rgba(255, 138, 0, 0.30);
    border-radius: 16px;
    padding: 0.85rem 1rem;
    backdrop-filter: blur(6px);
    box-shadow: 0 0 18px rgba(120, 50, 180, 0.12);
}}
[data-testid="stChatMessage"] p {{
    color: #fff3e0 !important;
}}
[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"],
[id="Bottom"] {{
    background: transparent !important;
}}
[data-testid="stChatInput"] {{
    background: transparent !important;
    border: none !important;
}}
[data-testid="stChatInput"] > div {{
    background: rgba(30, 10, 42, 0.88) !important;
    border: 1px solid rgba(255, 138, 0, 0.50) !important;
    border-radius: 14px !important;
}}
[data-testid="stChatInput"] > div:focus-within {{
    border-color: #ffb347 !important;
    box-shadow: 0 0 16px rgba(255, 138, 0, 0.25);
}}
[data-testid="stChatInput"] textarea,
[data-testid="stChatInputTextArea"] {{
    background: transparent !important;
    color: #fff3e0 !important;
    -webkit-text-fill-color: #fff3e0 !important;
}}
[data-testid="stChatInput"] textarea::placeholder,
[data-testid="stChatInputTextArea"]::placeholder {{
    color: rgba(255, 220, 180, 0.65) !important;
    -webkit-text-fill-color: rgba(255, 220, 180, 0.65) !important;
    opacity: 1 !important;
}}
[data-testid="stChatInput"] button svg {{
    fill: #ffb347 !important;
}}
</style>
"""


def apply_background():
    """把本地图片设为整个 Streamlit 页面的背景，并压暗以保证文字可读。"""
    mtime = BACKGROUND_IMAGE.stat().st_mtime if BACKGROUND_IMAGE.exists() else 0.0
    css = build_background_css(str(BACKGROUND_IMAGE), mtime)
    if css:
        st.markdown(css, unsafe_allow_html=True)


apply_background()

# ---------- 标题 ----------
st.title("🎃 万圣节重生系统")
st.caption("👻 万圣节限定 · 基于 DeepSeek + LangChain 的智能客服助手")

# ---------- 初始化会话状态 ----------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "🎃 万圣节快乐！我是智能客服小秋秋，很高兴为您服务！\n\n"
                "我可以帮您：\n"
                "📦 查询订单状态\n"
                "📱 查询产品信息\n"
                "🔧 处理退换货\n"
                "📞 转接人工客服"
            ),
        }
    ]

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# ---------- 侧边栏 ----------
with st.sidebar:
    st.markdown("### 🔧 设置")
    st.markdown(f"**会话ID**: `{st.session_state.session_id}`")

    if st.button("🔄 重置对话", use_container_width=True):
        try:
            response = requests.post(
                f"{API_BASE_URL}/api/chat/reset",
                params={"session_id": st.session_state.session_id},
                timeout=5,
            )
            if response.status_code == 200:
                st.session_state.messages = [
                    {"role": "assistant", "content": "🎃 对话已重置，有什么可以帮您的？"}
                ]
                st.session_state.pending_prompt = None
                st.rerun()
            else:
                st.error(f"重置失败: HTTP {response.status_code}")
        except Exception as e:
            st.error(f"重置失败: {str(e)}")

    st.markdown("---")
    st.markdown("### 💡 示例提问")
    examples = [
        "帮我查一下订单ORD001",
        "iPhone 15 Pro多少钱？",
        "查一下华为Mate80有货吗",
    ]
    for ex in examples:
        if st.button(ex, key=ex, use_container_width=True):
            st.session_state.pending_prompt = ex
            st.rerun()

    st.markdown("---")
    st.markdown("### 📊 系统状态")
    try:
        resp = requests.get(f"{API_BASE_URL}/health", timeout=2)
        if resp.status_code == 200:
            st.success("✅ 后端服务正常")
        else:
            st.warning(f"⚠️ 后端状态异常 (HTTP {resp.status_code})")
    except Exception:
        st.error("❌ 后端服务未启动（请先运行 uvicorn app.main:app --reload）")

# ---------- 显示历史消息 ----------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ---------- 聊天输入 ----------
prompt = st.chat_input("🎃 请输入您的问题...")
if not prompt and st.session_state.pending_prompt:
    prompt = st.session_state.pending_prompt
    st.session_state.pending_prompt = None

if prompt:
    # 添加用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 调用非流式 API
    with st.chat_message("assistant"):
        full_response = ""

        with st.spinner("思考中..."):
            try:
                response = requests.post(
                    f"{API_BASE_URL}/api/chat",
                    json={
                        "message": prompt,
                        "session_id": st.session_state.session_id,
                        "temperature": 0.7,
                    },
                    timeout=120,
                )
                if response.status_code == 200:
                    result = response.json()
                    full_response = result.get("data", {}).get("reply", "")
                    if not full_response:
                        full_response = f"未获取到回复: {result}"
                else:
                    try:
                        error_result = response.json()
                        detail = (
                            error_result.get("msg")
                            or error_result.get("message")
                            or response.text
                        )
                    except Exception:
                        detail = response.text
                    full_response = f"请求失败 (HTTP {response.status_code}): {detail}"
                    st.error(full_response)
            except Exception as e:
                full_response = f"连接失败: {str(e)}"
                st.error(full_response)

        if full_response:
            st.markdown(full_response)
            st.session_state.messages.append(
                {"role": "assistant", "content": full_response}
            )

        st.rerun()
