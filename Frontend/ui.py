import streamlit as st
import requests
import time
import re

# ─── Config ───────────────────────────────────────────────────────────────────

API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="DocuMind — AI Document Intelligence",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Background */
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
    min-height: 100vh;
}

/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: visible; }

/* Sidebar */
[data-testid="stSidebar"] {
    background: rgba(15, 12, 41, 0.92) !important;
    border-right: 1px solid rgba(255,255,255,0.08) !important;
}
[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: rgba(102,126,234,0.08) !important;
    border: 2px dashed rgba(167,139,250,0.5) !important;
    border-radius: 12px !important;
    padding: 12px !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: rgba(167,139,250,0.85) !important;
    background: rgba(102,126,234,0.14) !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] {
    color: rgba(255,255,255,0.6) !important;
}

/* Stat card */
.stat-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 8px;
    color: rgba(255,255,255,0.7);
    font-size: 0.83rem;
}
.stat-card span { color: #a78bfa; font-weight: 600; }

/* Status pills */
.pill-ready {
    display: inline-block;
    background: rgba(52,211,153,0.15);
    border: 1px solid rgba(52,211,153,0.4);
    color: #34d399;
    border-radius: 50px;
    padding: 5px 14px;
    font-size: 0.78rem;
    font-weight: 600;
    margin: 6px 0 10px 0;
}
.pill-empty {
    display: inline-block;
    background: rgba(251,191,36,0.12);
    border: 1px solid rgba(251,191,36,0.35);
    color: #fbbf24;
    border-radius: 50px;
    padding: 5px 14px;
    font-size: 0.78rem;
    font-weight: 600;
    margin: 6px 0 10px 0;
}

/* Hero header */
.hero-header {
    background: linear-gradient(135deg, rgba(102,126,234,0.2) 0%, rgba(118,75,162,0.2) 100%);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 18px;
    padding: 24px 32px;
    margin-bottom: 20px;
    backdrop-filter: blur(10px);
}
.hero-header h1 {
    font-size: 1.9rem;
    font-weight: 700;
    background: linear-gradient(90deg, #a78bfa, #60a5fa, #34d399);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0 0 4px 0;
}
.hero-header p {
    color: rgba(255,255,255,0.5);
    font-size: 0.9rem;
    margin: 0 0 10px 0;
}

/* Chat bubbles */
.msg-user {
    display: flex;
    justify-content: flex-end;
    margin-bottom: 16px;
    animation: fadeUp 0.3s ease;
}
.msg-bot {
    display: flex;
    justify-content: flex-start;
    margin-bottom: 16px;
    animation: fadeUp 0.3s ease;
}
@keyframes fadeUp {
    from { opacity: 0; transform: translateY(10px); }
    to   { opacity: 1; transform: translateY(0); }
}
.bubble-user {
    max-width: 72%;
    padding: 12px 16px;
    border-radius: 18px 18px 4px 18px;
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: #fff;
    font-size: 0.88rem;
    line-height: 1.6;
    box-shadow: 0 4px 16px rgba(102,126,234,0.3);
}
.bubble-bot {
    max-width: 72%;
    padding: 12px 16px;
    border-radius: 18px 18px 18px 4px;
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.11);
    color: rgba(255,255,255,0.88);
    font-size: 0.88rem;
    line-height: 1.6;
}
.avatar {
    width: 32px; height: 32px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 0.95rem; flex-shrink: 0; margin-top: 2px;
}
.avatar-user {
    background: linear-gradient(135deg,#667eea,#764ba2);
    margin-left: 8px; order: 2;
}
.avatar-bot {
    background: rgba(255,255,255,0.08);
    border: 1px solid rgba(255,255,255,0.15);
    margin-right: 8px;
}
.source-badge {
    display: inline-block;
    background: rgba(96,165,250,0.13);
    border: 1px solid rgba(96,165,250,0.3);
    color: #60a5fa;
    font-size: 0.72rem;
    padding: 2px 9px;
    border-radius: 50px;
    margin-top: 6px;
}

/* Empty chat */
.empty-chat {
    text-align: center;
    padding: 60px 20px;
    color: rgba(255,255,255,0.28);
}
.empty-chat .icon { font-size: 3.5rem; margin-bottom: 10px; }
.empty-chat p { font-size: 0.9rem; }

/* Buttons */
.stButton > button {
    border-radius: 10px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
    transition: all 0.2s ease !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #667eea, #764ba2) !important;
    border: none !important;
    color: #fff !important;
    box-shadow: 0 4px 14px rgba(102,126,234,0.4) !important;
}
.stButton > button[kind="primary"]:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 18px rgba(102,126,234,0.55) !important;
}
.stButton > button[kind="secondary"] {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    color: rgba(255,255,255,0.75) !important;
}

/* Text input */
.stTextInput > div > div > input {
    background: rgba(255,255,255,0.06) !important;
    border: 1px solid rgba(255,255,255,0.13) !important;
    border-radius: 12px !important;
    color: #fff !important;
    padding: 13px 16px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.9rem !important;
}
.stTextInput > div > div > input:focus {
    border-color: rgba(167,139,250,0.6) !important;
    box-shadow: 0 0 0 3px rgba(167,139,250,0.12) !important;
    outline: none !important;
}
.stTextInput > div > div > input::placeholder {
    color: rgba(255,255,255,0.28) !important;
}

/* Sticky bottom input */
div[data-testid="stVerticalBlock"]:has(#sticky-anchor) {
    position: fixed !important;
    bottom: 0 !important;
    left: 0 !important;
    right: 0 !important;
    z-index: 999 !important;
    background: rgba(15,12,41,0.96) !important;
    padding: 14px 24px 18px 24px !important;
    border-top: 1px solid rgba(255,255,255,0.07) !important;
    backdrop-filter: blur(16px) !important;
}
#sticky-anchor { display: none; }

/* Padding so chat doesn't hide under sticky bar */
.main .block-container {
    padding-bottom: 130px !important;
    padding-top: 1rem !important;
}

hr { border-color: rgba(255,255,255,0.07) !important; }
.stAlert { border-radius: 10px !important; }
</style>
""", unsafe_allow_html=True)

# ─── Session State ────────────────────────────────────────────────────────────

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pdf_loaded" not in st.session_state:
    st.session_state.pdf_loaded = False
if "filenames" not in st.session_state:
    st.session_state.filenames = []
if "num_chunks" not in st.session_state:
    st.session_state.num_chunks = 0
if "chunks_per_file" not in st.session_state:
    st.session_state.chunks_per_file = {}

# ─── Helpers ──────────────────────────────────────────────────────────────────

def fetch_status():
    try:
        r = requests.get(f"{API_BASE}/status", timeout=5)
        if r.status_code == 200:
            data = r.json()
            st.session_state.pdf_loaded = data["loaded"]
            st.session_state.filenames = data["filenames"]
            st.session_state.num_chunks = data["num_chunks"]
            st.session_state.chunks_per_file = data.get("chunks_per_file", {})
    except Exception:
        pass


def render_message(role: str, content: str, sources: int = 0):
    if role == "user":
        st.markdown(f"""
        <div class="msg-user">
            <div class="bubble-user">{content}</div>
            <div class="avatar avatar-user">👤</div>
        </div>""", unsafe_allow_html=True)
    else:
        badge = f'<div class="source-badge">📄 {sources} chunk{"s" if sources != 1 else ""} referenced</div>' if sources else ""
        st.markdown(f"""
        <div class="msg-bot">
            <div class="avatar avatar-bot">🔮</div>
            <div class="bubble-bot">{content}{badge}</div>
        </div>""", unsafe_allow_html=True)


# ─── Sync on load ─────────────────────────────────────────────────────────────

fetch_status()

# ─── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:

    st.markdown("## 🔮 DocuMind")
    st.markdown("---")

    # ── Upload Section ──────────────────────────────────────────────────────
    st.markdown("### ⬆️ Upload PDFs")

    uploaded_files = st.file_uploader(
        label="Drop PDFs here or click to browse",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        if st.button("🚀 Process & Add PDFs", type="primary", use_container_width=True):
            with st.spinner(f"Embedding {len(uploaded_files)} file(s)…"):
                try:
                    files_payload = [
                        ("files", (uf.name, uf.getvalue(), "application/pdf"))
                        for uf in uploaded_files
                    ]
                    resp = requests.post(f"{API_BASE}/upload", files=files_payload, timeout=300)
                    if resp.status_code == 200:
                        data = resp.json()
                        processed = data.get("processed", [])
                        errors = data.get("errors", [])
                        if processed:
                            lines = [f"**{p['filename']}** — {p['num_pages']} pages, {p['num_chunks']} chunks" for p in processed]
                            st.success("✅ Processed:\n\n" + "\n\n".join(lines))
                        for err in errors:
                            st.warning(f"⚠️ {err['filename']}: {err['error']}")
                        fetch_status()
                        st.rerun()
                    else:
                        st.error(f"❌ {resp.json().get('detail', 'Upload failed.')}")
                except requests.exceptions.ConnectionError:
                    st.error("❌ Could not reach the backend. Make sure it is running.")
                except Exception:
                    st.error("❌ An unexpected error occurred.")

    st.markdown("---")

    # ── Loaded Files ────────────────────────────────────────────────────────
    if st.session_state.pdf_loaded:
        st.markdown(f"""
        <div class="stat-card">📚 PDFs loaded: <span>{len(st.session_state.filenames)}</span></div>
        <div class="stat-card">🧩 Total chunks: <span>{st.session_state.num_chunks}</span></div>
        """, unsafe_allow_html=True)
        st.markdown('<div class="pill-ready">● Ready — Ask away!</div>', unsafe_allow_html=True)

        st.markdown("**Loaded Files**")
        for fname in st.session_state.filenames:
            chunks = st.session_state.chunks_per_file.get(fname, "?")
            c1, c2 = st.columns([4, 1])
            with c1:
                st.markdown(
                    f'<div style="font-size:0.8rem;color:rgba(255,255,255,0.75);padding:4px 0">'
                    f'📄 <span style="color:#a78bfa;font-weight:600">{fname}</span>'
                    f'<br><span style="color:rgba(255,255,255,0.35);font-size:0.72rem">{chunks} chunks</span></div>',
                    unsafe_allow_html=True
                )
            with c2:
                if st.button("✕", key=f"rm_{fname}", help=f"Remove {fname}"):
                    with st.spinner(f"Removing…"):
                        try:
                            r = requests.delete(f"{API_BASE}/remove/{fname}", timeout=60)
                            if r.status_code == 200:
                                fetch_status()
                                st.rerun()
                            else:
                                st.error("❌ Could not remove.")
                        except Exception:
                            st.error("❌ Could not reach the backend.")

        st.markdown("---")

        if st.button("🗑️ Clear All PDFs", type="secondary", use_container_width=True):
            with st.spinner("Clearing…"):
                try:
                    r = requests.delete(f"{API_BASE}/clear", timeout=10)
                    if r.status_code == 200:
                        fetch_status()
                        st.session_state.messages = []
                        st.rerun()
                    else:
                        st.error("❌ Could not clear.")
                except Exception:
                    st.error("❌ Could not reach the backend.")
    else:
        st.markdown('<div class="pill-empty">○ No PDFs loaded yet</div>', unsafe_allow_html=True)

    st.markdown("---")

    if st.session_state.messages:
        if st.button("💬 Clear Chat", type="secondary", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    st.markdown(
        '<div style="color:rgba(255,255,255,0.2);font-size:0.72rem;text-align:center;margin-top:20px">'
        'DocuMind · Powered by Gemini</div>',
        unsafe_allow_html=True
    )

# ─── Main Area ────────────────────────────────────────────────────────────────

# Hero header
if st.session_state.pdf_loaded:
    count = len(st.session_state.filenames)
    badge = f'<span class="pill-ready">● {count} PDF{"s" if count != 1 else ""} loaded</span>'
else:
    badge = '<span class="pill-empty">○ Upload a PDF to get started</span>'

st.markdown(f"""
<div class="hero-header">
    <h1>🔮 DocuMind</h1>
    <p>AI-powered intelligence across your documents — upload PDFs and ask anything.</p>
    {badge}
</div>
""", unsafe_allow_html=True)

# ── Chat Display ──────────────────────────────────────────────────────────────

if not st.session_state.messages:
    if st.session_state.pdf_loaded:
        st.markdown("""
        <div class="empty-chat">
            <div class="icon">💬</div>
            <p>Your PDFs are ready!<br>Ask your first question below.</p>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="empty-chat">
            <div class="icon">📤</div>
            <p>Upload one or more PDFs using the panel on the left<br>to get started.</p>
        </div>""", unsafe_allow_html=True)
else:
    for msg in st.session_state.messages:
        render_message(msg["role"], msg["content"], msg.get("sources", 0))

# ── Sticky Input Bar ──────────────────────────────────────────────────────────

with st.container():
    st.markdown('<div id="sticky-anchor"></div>', unsafe_allow_html=True)
    col1, col2 = st.columns([6, 1])
    with col1:
        question = st.text_input(
            "q",
            placeholder="Ask a question across your PDFs…" if st.session_state.pdf_loaded else "Upload a PDF first…",
            label_visibility="collapsed",
            key="question_input",
            disabled=not st.session_state.pdf_loaded,
        )
    with col2:
        ask_clicked = st.button(
            "Ask ➤",
            type="primary",
            use_container_width=True,
            disabled=not st.session_state.pdf_loaded,
        )

# ── Handle Query ──────────────────────────────────────────────────────────────

if ask_clicked and question.strip():
    st.session_state.messages.append({"role": "user", "content": question.strip()})

    with st.spinner("🔮 Thinking…"):
        try:
            resp = requests.post(
                f"{API_BASE}/query",
                json={"question": question.strip()},
                timeout=60,
            )
            if resp.status_code == 200:
                data = resp.json()
                st.session_state.messages.append({
                    "role": "bot",
                    "content": data["answer"],
                    "sources": data["sources"],
                })
            else:
                err = resp.json().get("detail", "Unknown error")
                st.session_state.messages.append({
                    "role": "bot", "content": f"⚠️ {err}", "sources": 0
                })
        except requests.exceptions.ConnectionError:
            st.session_state.messages.append({
                "role": "bot",
                "content": "❌ Could not reach the backend. Please make sure it is running.",
                "sources": 0,
            })
        except Exception:
            st.session_state.messages.append({
                "role": "bot",
                "content": "❌ Something went wrong. Please try again.",
                "sources": 0,
            })

    st.rerun()
