# ui.py
import uuid
import requests
import streamlit as st

API_BASE = "http://127.0.0.1:9000"

st.set_page_config(page_title="AI API Support Chatbot", page_icon="🤖", layout="centered")
st.title("🤖 AI API Support Chatbot")

# Session state
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "chat" not in st.session_state:
    st.session_state.chat = []  # list[(role, text)]
if "awaiting_tx" not in st.session_state:
    st.session_state.awaiting_tx = False

with st.sidebar:
    st.markdown("**Backend**")
    API_BASE = st.text_input("FastAPI URL", API_BASE)

# Chat history
for role, text in st.session_state.chat:
    st.markdown(f"**{role}:** {text}")

# Transaction ID field (optional; handy when bot asks)
tx_input = st.text_input("Transaction ID (optional)")

user_msg = st.chat_input("Type your message…")
if user_msg:
    st.session_state.chat.append(("Customer", user_msg))
    payload = {
        "session_id": st.session_state.session_id,
        "message": user_msg,
        "transaction_id": tx_input.strip() or None,
    }
    try:
        r = requests.post(f"{API_BASE}/chat", json=payload, timeout=60)
        data = r.json()
        bot = data.get("response", "No reply")
        st.session_state.chat.append(("Bot", bot))

        # show follow-up if present
        fu = data.get("follow_up")
        if fu:
            st.session_state.chat.append(("Bot", fu))

        st.session_state.awaiting_tx = data.get("stage") == "awaiting_tx"
    except Exception as e:
        st.session_state.chat.append(("Bot", f"Error contacting backend: {e}"))

    st.rerun()
