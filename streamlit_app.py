"""CDC 排樁與 CCP 進度模型：輸入共用密碼後，解開 piles.enc 並放進 model.html 顯示。

password（共用密碼）和 data_key（解密金鑰）都放在 Streamlit 的 Secrets，
不要寫進程式或 repo。piles.enc 是加密檔，沒有 data_key 就讀不出樁位和日期。
"""
import hmac
import json
import time
import zlib
from pathlib import Path

import streamlit as st
from cryptography.fernet import Fernet, InvalidToken

HERE = Path(__file__).parent
PLACEHOLDER = "請改成你要的密碼"


def secret(name: str) -> str:
    try:
        return str(st.secrets[name]).strip()
    except (KeyError, FileNotFoundError):
        return ""

st.set_page_config(page_title="CDC 排樁與 CCP 進度模型", layout="wide")


def unlocked() -> bool:
    if st.session_state.get("ok"):
        return True
    password = secret("password")
    st.subheader("CDC 排樁與 CCP 進度模型")
    if not password or password == PLACEHOLDER:  # 沒設密碼就不顯示任何數據
        st.error("還沒設定密碼。請管理者到 Streamlit 的 Settings → Secrets 加上 password。")
        return False
    with st.form("login", border=False):
        typed = st.text_input("密碼", type="password")
        sent = st.form_submit_button("進入", type="primary")
    if sent:
        if hmac.compare_digest(typed.strip().encode(), password.encode()):
            st.session_state["ok"] = True
            st.rerun()
        time.sleep(1)  # 拖慢亂猜密碼
        st.error("密碼不對，請再試一次。")
    return False


if not unlocked():
    st.stop()

# 讓模型填滿整個畫面，嵌進平台時不留白邊
st.markdown(
    """<style>
    [data-testid="stHeader"], [data-testid="stToolbar"], footer {display: none;}
    [data-testid="stMain"], .stMain {overflow: hidden;}
    [data-testid="stMainBlockContainer"] {padding: 0 !important; max-width: none !important;}
    [data-testid="stVerticalBlock"] {gap: 0 !important;}
    [data-testid="stIFrame"] {height: 100vh !important; height: 100dvh !important; display: block;}
    </style>""",
    unsafe_allow_html=True,
)


@st.cache_data
def page(key: str) -> str:
    data = json.loads(zlib.decompress(Fernet(key).decrypt((HERE / "piles.enc").read_bytes())))
    text = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    return (HERE / "model.html").read_text(encoding="utf-8").replace("__DATA__", text)


try:
    html = page(secret("data_key"))
except (InvalidToken, ValueError):
    st.error("解密金鑰不對或還沒設定。請管理者檢查 Streamlit 的 Settings → Secrets 裡的 data_key。")
    st.stop()

st.iframe(html, height=800, alt="排樁與 CCP 3D 進度模型")
