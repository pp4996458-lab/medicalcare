# =============================================
#   MindCare — Streamlit Entry Point
#   streamlit_app.py
#
#   A Streamlit-based UI for the MindCare
#   Mental Health Companion.
#
#   Reuses the existing AI and database modules
#   (ai/sentiment, ai/safety, ai/response,
#    database/database, database/users).
#
#   IMPORTANT: This is a student project,
#   NOT a clinical tool.
# =============================================

import streamlit as st
import time
import logging
from datetime import datetime, timedelta
from collections import Counter

from werkzeug.security import generate_password_hash, check_password_hash

from ai.sentiment import analyze_sentiment
from ai.response import generate_response, ConversationContext
from ai.safety import check_safety, get_safety_response
from database.database import init_db, save_chat, get_chat_history
from database.users import init_users_db, create_user, get_user

# ---------------------------------------------------------------------------
#  Logging & initialization
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.ERROR)

init_db()
init_users_db()

MAX_MESSAGE_LENGTH = 1000

# ---------------------------------------------------------------------------
#  Page config — must be the first Streamlit command
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="MindCare — Mental Health Companion",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
#  Global CSS — reproduces the MindCare dark-purple brand identity
# ---------------------------------------------------------------------------
def inject_global_css():
    st.markdown("""
    <style>
    /* ---------- Google font ---------- */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    /* ---------- Root variables ---------- */
    :root {
        --bg-primary:   #0a0a1a;
        --bg-card:      rgba(255,255,255,0.04);
        --bg-card-hover:rgba(255,255,255,0.08);
        --text-primary: #f0f0f5;
        --text-secondary: #a0a0c0;
        --accent:       #7c5cfc;
        --accent-glow:  rgba(124,92,252,0.35);
        --accent2:      #00d2ff;
        --danger:       #ff6b6b;
        --success:      #51cf66;
        --warning:      #fcc419;
        --radius:       14px;
        --transition:   0.25s cubic-bezier(.4,0,.2,1);
    }

    /* ---------- Body ---------- */
    html, body, [data-testid="stAppViewContainer"],
    [data-testid="stApp"] {
        background: var(--bg-primary) !important;
        color: var(--text-primary) !important;
        font-family: 'Inter', sans-serif !important;
    }
    [data-testid="stHeader"] { background: transparent !important; }
    [data-testid="stSidebar"]  { background: #0d0d24 !important; }
    [data-testid="stSidebar"] * { color: var(--text-primary) !important; }

    /* ---------- Hide default Streamlit branding ---------- */
    #MainMenu, footer, header { visibility: hidden; }
    .stDeployButton { display: none !important; }

    /* ---------- Cards ---------- */
    .mc-card {
        background: var(--bg-card);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: var(--radius);
        padding: 1.5rem;
        margin-bottom: 1rem;
        backdrop-filter: blur(12px);
        transition: var(--transition);
    }
    .mc-card:hover {
        background: var(--bg-card-hover);
        border-color: rgba(124,92,252,0.25);
        box-shadow: 0 0 24px var(--accent-glow);
    }

    /* ---------- Gradient headings ---------- */
    .mc-gradient-text {
        background: linear-gradient(135deg, var(--accent), var(--accent2));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
    }

    /* ---------- Chat bubbles ---------- */
    .mc-bubble {
        padding: 0.9rem 1.2rem;
        border-radius: 16px;
        margin: 0.4rem 0;
        max-width: 80%;
        line-height: 1.55;
        font-size: 0.95rem;
        animation: fadeSlide 0.3s ease;
    }
    .mc-bubble-user {
        background: linear-gradient(135deg, #7c5cfc, #6c4cf0);
        color: #fff;
        margin-left: auto;
        border-bottom-right-radius: 4px;
    }
    .mc-bubble-bot {
        background: var(--bg-card);
        border: 1px solid rgba(255,255,255,0.08);
        color: var(--text-primary);
        border-bottom-left-radius: 4px;
    }
    @keyframes fadeSlide {
        from { opacity: 0; transform: translateY(8px); }
        to   { opacity: 1; transform: translateY(0); }
    }

    /* ---------- Stat cards ---------- */
    .mc-stat-card {
        background: var(--bg-card);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: var(--radius);
        padding: 1.25rem;
        text-align: center;
        transition: var(--transition);
    }
    .mc-stat-card:hover {
        border-color: rgba(124,92,252,0.3);
        box-shadow: 0 0 20px var(--accent-glow);
        transform: translateY(-2px);
    }
    .mc-stat-value {
        font-size: 2rem; font-weight: 800;
        background: linear-gradient(135deg, var(--accent), var(--accent2));
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .mc-stat-label { color: var(--text-secondary); font-size: 0.85rem; margin-top: 4px; }

    /* ---------- History cards ---------- */
    .mc-history-card {
        background: var(--bg-card);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: var(--radius);
        padding: 1.2rem;
        margin-bottom: 0.75rem;
        transition: var(--transition);
    }
    .mc-history-card:hover {
        border-color: rgba(124,92,252,0.2);
        box-shadow: 0 0 16px rgba(124,92,252,0.15);
    }

    /* ---------- Mood pill ---------- */
    .mc-mood-pill {
        display: inline-block;
        padding: 3px 12px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 6px;
    }

    /* ---------- Breathing circle ---------- */
    .mc-breath-circle {
        width: 180px; height: 180px;
        border-radius: 50%;
        display: flex; align-items: center; justify-content: center;
        font-size: 3rem;
        margin: 2rem auto;
        transition: all 1s ease-in-out;
        box-shadow: 0 0 40px var(--accent-glow);
    }
    .mc-breath-inhale  { background: linear-gradient(135deg,#7c5cfc,#00d2ff); transform: scale(1.3); }
    .mc-breath-hold    { background: linear-gradient(135deg,#fcc419,#fd9644); transform: scale(1.3); }
    .mc-breath-exhale  { background: linear-gradient(135deg,#51cf66,#26de81); transform: scale(0.85); }
    .mc-breath-idle    { background: var(--bg-card); border: 2px solid rgba(255,255,255,0.1); transform: scale(1); }

    /* ---------- Landing hero ---------- */
    .mc-hero { text-align: center; padding: 3rem 1rem 2rem; }
    .mc-hero h1 { font-size: 3rem; font-weight: 800; margin-bottom: 0.5rem; }
    .mc-hero p  { color: var(--text-secondary); font-size: 1.15rem; max-width: 600px; margin: 0 auto 1.5rem; }

    /* ---------- Feature grid ---------- */
    .mc-feature-card {
        background: var(--bg-card);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: var(--radius);
        padding: 1.5rem;
        text-align: center;
        transition: var(--transition);
        height: 100%;
    }
    .mc-feature-card:hover {
        border-color: rgba(124,92,252,0.3);
        box-shadow: 0 0 24px var(--accent-glow);
        transform: translateY(-4px);
    }
    .mc-feature-icon { font-size: 2.5rem; margin-bottom: 0.75rem; }

    /* ---------- Auth forms ---------- */
    .mc-auth-container {
        max-width: 420px;
        margin: 4rem auto;
        background: var(--bg-card);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: var(--radius);
        padding: 2.5rem;
        backdrop-filter: blur(12px);
    }
    .mc-auth-container h2 { text-align: center; margin-bottom: 0.5rem; }
    .mc-auth-container p  { text-align: center; color: var(--text-secondary); font-size: 0.9rem; margin-bottom: 1.5rem; }

    /* ---------- Streamlit overrides ---------- */
    .stButton > button {
        background: linear-gradient(135deg, var(--accent), #6c4cf0) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.6rem 1.5rem !important;
        font-weight: 600 !important;
        font-family: 'Inter', sans-serif !important;
        transition: var(--transition) !important;
    }
    .stButton > button:hover {
        box-shadow: 0 0 20px var(--accent-glow) !important;
        transform: translateY(-1px) !important;
    }
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        border-radius: 10px !important;
        color: var(--text-primary) !important;
        font-family: 'Inter', sans-serif !important;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: var(--accent) !important;
        box-shadow: 0 0 12px var(--accent-glow) !important;
    }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        background: transparent;
    }
    .stTabs [data-baseweb="tab"] {
        background: var(--bg-card) !important;
        border-radius: 10px !important;
        color: var(--text-secondary) !important;
        border: 1px solid rgba(255,255,255,0.06) !important;
        padding: 0.5rem 1rem !important;
        font-family: 'Inter', sans-serif !important;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, var(--accent), #6c4cf0) !important;
        color: white !important;
        border-color: var(--accent) !important;
    }

    /* Metric styling */
    [data-testid="stMetric"] {
        background: var(--bg-card);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: var(--radius);
        padding: 1rem;
    }
    [data-testid="stMetricValue"] {
        background: linear-gradient(135deg, var(--accent), var(--accent2));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
    }

    /* Divider */
    hr { border-color: rgba(255,255,255,0.06) !important; }

    /* Disclaimer banner */
    .mc-disclaimer {
        background: rgba(255,107,107,0.08);
        border: 1px solid rgba(255,107,107,0.2);
        border-radius: var(--radius);
        padding: 0.8rem 1.2rem;
        font-size: 0.85rem;
        color: #ffaaaa;
        margin-bottom: 1rem;
    }

    /* Chat container */
    .mc-chat-container {
        max-height: 480px;
        overflow-y: auto;
        padding: 1rem;
        background: rgba(0,0,0,0.2);
        border-radius: var(--radius);
        border: 1px solid rgba(255,255,255,0.04);
        margin-bottom: 1rem;
    }

    /* scrollbar */
    .mc-chat-container::-webkit-scrollbar { width: 6px; }
    .mc-chat-container::-webkit-scrollbar-track { background: transparent; }
    .mc-chat-container::-webkit-scrollbar-thumb { background: rgba(124,92,252,0.3); border-radius: 3px; }

    /* Steps */
    .mc-step {
        text-align: center;
        padding: 1.5rem 1rem;
        background: var(--bg-card);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: var(--radius);
        transition: var(--transition);
    }
    .mc-step:hover { border-color: rgba(124,92,252,0.3); box-shadow: 0 0 20px var(--accent-glow); }
    .mc-step-num {
        display: inline-block;
        width: 36px; height: 36px; line-height: 36px;
        background: linear-gradient(135deg, var(--accent), var(--accent2));
        border-radius: 50%; font-weight: 700; font-size: 0.9rem;
        margin-bottom: 0.75rem; color: white;
    }

    /* Testimonial card */
    .mc-tcard {
        background: var(--bg-card);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: var(--radius);
        padding: 1.5rem;
        transition: var(--transition);
        height: 100%;
    }
    .mc-tcard:hover { border-color: rgba(124,92,252,0.3); box-shadow: 0 0 20px var(--accent-glow); }
    </style>
    """, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
#  Session state helpers
# ---------------------------------------------------------------------------
def _init_session():
    """Ensure all necessary session state keys exist."""
    defaults = {
        "logged_in": False,
        "username": "",
        "page": "landing",
        "chat_messages": [],      # list of dicts: role, content, mood, sentiment, confidence
        "conversation_context": None,  # ConversationContext per user session
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _get_context() -> ConversationContext:
    """Return (or create) the per-user ConversationContext."""
    if st.session_state.conversation_context is None:
        st.session_state.conversation_context = ConversationContext()
    return st.session_state.conversation_context


def _navigate(page: str):
    st.session_state.page = page


def _logout():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    _init_session()
    st.session_state.page = "landing"


# ---------------------------------------------------------------------------
#  Mood helpers
# ---------------------------------------------------------------------------
MOOD_EMOJIS = {
    "Happy": "😊", "Sad": "😢", "Stressed": "😰",
    "Anxious": "😟", "Angry": "😠", "Lonely": "😔",
    "Motivated": "💪", "Neutral": "😐",
}

MOOD_COLORS = {
    "Happy": "#51cf66", "Sad": "#748ffc", "Stressed": "#ff922b",
    "Anxious": "#fcc419", "Angry": "#ff6b6b", "Lonely": "#cc5de8",
    "Motivated": "#20c997", "Neutral": "#868e96",
}

SENTIMENT_COLORS = {
    "Positive": "#51cf66", "Negative": "#ff6b6b", "Neutral": "#868e96",
}


# ═══════════════════════════════════════════════
#  PAGE: LANDING
# ═══════════════════════════════════════════════
def page_landing():
    # Hero
    st.markdown("""
    <div class="mc-hero">
        <p style="color:#7c5cfc; font-weight:600; font-size:0.9rem; letter-spacing:2px; margin-bottom:0.5rem;">
            ● AI-POWERED MENTAL WELLNESS
        </p>
        <h1>Your mind deserves<br><span class="mc-gradient-text">a safe space</span></h1>
        <p>
            MindCare listens, understands your emotions, and responds with empathy —
            available 24/7, completely private.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # CTA Buttons
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🚀 Get Started Free", key="land_register", use_container_width=True):
                _navigate("register")
                st.rerun()
        with c2:
            if st.button("🔑 Sign In", key="land_login", use_container_width=True):
                _navigate("login")
                st.rerun()

    st.markdown("---")

    # Stats row
    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown('<div class="mc-stat-card"><div class="mc-stat-value">24/7</div><div class="mc-stat-label">Always Available</div></div>', unsafe_allow_html=True)
    with s2:
        st.markdown('<div class="mc-stat-card"><div class="mc-stat-value">100%</div><div class="mc-stat-label">Private & Secure</div></div>', unsafe_allow_html=True)
    with s3:
        st.markdown('<div class="mc-stat-card"><div class="mc-stat-value">AI</div><div class="mc-stat-label">Emotion Analysis</div></div>', unsafe_allow_html=True)

    st.markdown("---")

    # Features
    st.markdown('<p style="color:#7c5cfc; font-weight:600; font-size:0.85rem; text-align:center; letter-spacing:2px;">WHAT WE OFFER</p>', unsafe_allow_html=True)
    st.markdown('<h2 style="text-align:center; margin-bottom:1.5rem;">Everything you need for mental wellness</h2>', unsafe_allow_html=True)

    features = [
        ("🤖", "AI Companion", "An empathetic AI that understands your emotions and responds with care."),
        ("📊", "Mood Dashboard", "Visualise your emotional patterns over time with beautiful charts."),
        ("🧘", "Breathing Exercises", "Guided breathing sessions to calm anxiety and center your mind."),
        ("🔒", "100% Private", "Your conversations are yours alone. We never share your data."),
        ("🚨", "Crisis Detection", "Smart safety checks that recognise distress and provide resources."),
        ("📜", "Chat History", "Review past conversations to track your progress."),
    ]
    cols = st.columns(3)
    for i, (icon, title, desc) in enumerate(features):
        with cols[i % 3]:
            st.markdown(f"""
            <div class="mc-feature-card">
                <div class="mc-feature-icon">{icon}</div>
                <h4>{title}</h4>
                <p style="color:var(--text-secondary); font-size:0.9rem;">{desc}</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    # How it works
    st.markdown('<p style="color:#7c5cfc; font-weight:600; font-size:0.85rem; text-align:center; letter-spacing:2px;">SIMPLE PROCESS</p>', unsafe_allow_html=True)
    st.markdown('<h2 style="text-align:center; margin-bottom:1.5rem;">Start feeling better in 3 steps</h2>', unsafe_allow_html=True)

    steps = [
        ("01", "✍️", "Create your account", "Sign up for free in seconds — no credit card."),
        ("02", "💬", "Share how you feel", "Type freely. MindCare listens without judgement."),
        ("03", "🌱", "Grow & track progress", "Use your dashboard to see trends and celebrate growth."),
    ]
    cols = st.columns(3)
    for i, (num, icon, title, desc) in enumerate(steps):
        with cols[i]:
            st.markdown(f"""
            <div class="mc-step">
                <div class="mc-step-num">{num}</div>
                <div style="font-size:2rem; margin-bottom:0.5rem;">{icon}</div>
                <h4>{title}</h4>
                <p style="color:var(--text-secondary); font-size:0.88rem;">{desc}</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    # Testimonials
    st.markdown('<p style="color:#7c5cfc; font-weight:600; font-size:0.85rem; text-align:center; letter-spacing:2px;">REAL STORIES</p>', unsafe_allow_html=True)
    st.markdown('<h2 style="text-align:center; margin-bottom:1.5rem;">People who found their calm</h2>', unsafe_allow_html=True)

    testimonials = [
        ("Sarah K.", "Student", "MindCare helped me recognise my anxiety patterns. The breathing exercises are a game changer.", "#a29bfe"),
        ("Marcus T.", "Software Engineer", "Talking to MindCare every evening genuinely improved my mood. It feels like it truly listens.", "#fd79a8"),
        ("Aisha R.", "Teacher", "The mood dashboard showed me I was consistently low on Mondays. Small insight, big change.", "#55efc4"),
    ]
    cols = st.columns(3)
    for i, (name, role, quote, color) in enumerate(testimonials):
        with cols[i]:
            st.markdown(f"""
            <div class="mc-tcard">
                <p style="color:#ffd700; margin-bottom:0.75rem;">★★★★★</p>
                <p style="font-style:italic; color:var(--text-secondary); margin-bottom:1rem;">"{quote}"</p>
                <div style="display:flex; align-items:center; gap:0.75rem;">
                    <div style="width:36px;height:36px;border-radius:50%;background:{color};
                                display:flex;align-items:center;justify-content:center;font-weight:700;font-size:0.9rem;">
                        {name[0]}
                    </div>
                    <div>
                        <strong>{name}</strong><br>
                        <span style="color:var(--text-secondary);font-size:0.8rem;">{role}</span>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align:center; padding:1rem; color:var(--text-secondary); font-size:0.82rem;">
        <p>🧠 <strong>MindCare</strong></p>
        <p>MindCare is a wellness support tool, not a substitute for professional mental health care.<br>
        If you are in crisis, please contact a qualified professional or emergency services.</p>
        <p style="margin-top:0.5rem;">© 2025 MindCare. All rights reserved.</p>
    </div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════
#  PAGE: REGISTER
# ═══════════════════════════════════════════════
def page_register():
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("""
        <div style="text-align:center; margin-top:2rem; margin-bottom:1rem;">
            <span style="font-size:3rem;">🧠</span>
            <h2 style="margin-top:0.5rem;">Create Account</h2>
            <p style="color:var(--text-secondary); font-size:0.9rem;">Join MindCare — free, private, always here for you.</p>
        </div>
        """, unsafe_allow_html=True)

        with st.form("register_form"):
            username = st.text_input("Username", placeholder="Choose a username (min 3 chars)")
            password = st.text_input("Password", type="password", placeholder="Min 6 characters")
            confirm  = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
            submitted = st.form_submit_button("Create Account", use_container_width=True)

        if submitted:
            username = username.strip()
            if not username or not password:
                st.error("Username and password are required.")
            elif len(username) < 3:
                st.error("Username must be at least 3 characters.")
            elif len(password) < 6:
                st.error("Password must be at least 6 characters.")
            elif password != confirm:
                st.error("Passwords do not match.")
            elif get_user(username):
                st.error("Username already taken. Please choose another.")
            else:
                create_user(username, generate_password_hash(password))
                st.success("Account created! Please sign in.")
                time.sleep(1)
                _navigate("login")
                st.rerun()

        st.markdown("---")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("← Back to Home", key="reg_home", use_container_width=True):
                _navigate("landing")
                st.rerun()
        with c2:
            if st.button("Sign In Instead", key="reg_login", use_container_width=True):
                _navigate("login")
                st.rerun()


# ═══════════════════════════════════════════════
#  PAGE: LOGIN
# ═══════════════════════════════════════════════
def page_login():
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("""
        <div style="text-align:center; margin-top:2rem; margin-bottom:1rem;">
            <span style="font-size:3rem;">🧠</span>
            <h2 style="margin-top:0.5rem;">Welcome Back</h2>
            <p style="color:var(--text-secondary); font-size:0.9rem;">Sign in to continue your wellness journey.</p>
        </div>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Your username")
            password = st.text_input("Password", type="password", placeholder="Your password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)

        if submitted:
            username = username.strip()
            user = get_user(username)
            if user and check_password_hash(user["password"], password):
                st.session_state.logged_in = True
                st.session_state.username = username
                st.session_state.chat_messages = []
                st.session_state.conversation_context = ConversationContext()
                st.session_state.page = "chat"
                st.rerun()
            else:
                st.error("Invalid username or password.")

        st.markdown("---")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("← Back to Home", key="login_home", use_container_width=True):
                _navigate("landing")
                st.rerun()
        with c2:
            if st.button("Create Account", key="login_reg", use_container_width=True):
                _navigate("register")
                st.rerun()


# ═══════════════════════════════════════════════
#  SIDEBAR (shown when logged in)
# ═══════════════════════════════════════════════
def render_sidebar():
    with st.sidebar:
        st.markdown(f"""
        <div style="text-align:center; padding:1rem 0 0.5rem;">
            <span style="font-size:2.5rem;">🧠</span>
            <h3 style="margin:0.3rem 0 0;">MindCare</h3>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        if st.button("💬  Chat", key="sb_chat", use_container_width=True):
            _navigate("chat"); st.rerun()
        if st.button("📊  Dashboard", key="sb_dash", use_container_width=True):
            _navigate("dashboard"); st.rerun()
        if st.button("📜  History", key="sb_hist", use_container_width=True):
            _navigate("history"); st.rerun()
        if st.button("🧘  Relax & Breathe", key="sb_relax", use_container_width=True):
            _navigate("relax"); st.rerun()

        st.markdown("---")

        # User info
        initial = st.session_state.username[0].upper() if st.session_state.username else "U"
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:0.75rem; padding:0.5rem;">
            <div style="width:38px;height:38px;border-radius:50%;
                        background:linear-gradient(135deg,#7c5cfc,#00d2ff);
                        display:flex;align-items:center;justify-content:center;
                        font-weight:700;font-size:1rem;color:#fff;">{initial}</div>
            <div>
                <strong>{st.session_state.username}</strong><br>
                <span style="color:var(--text-secondary);font-size:0.8rem;">Wellness Member</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("⏻  Sign Out", key="sb_logout", use_container_width=True):
            _logout()
            st.rerun()


# ═══════════════════════════════════════════════
#  VIEW: CHAT
# ═══════════════════════════════════════════════
def view_chat():
    st.markdown("## 💬 Chat with MindCare")
    st.markdown('<p style="color:var(--text-secondary);">Share how you\'re feeling — I\'m here to listen.</p>', unsafe_allow_html=True)

    st.markdown("""
    <div class="mc-disclaimer">
        ℹ️ MindCare is a student project — NOT a therapist or medical professional.
        If you are in crisis, please contact emergency services or a crisis helpline.
    </div>
    """, unsafe_allow_html=True)

    # Initialize with greeting
    if not st.session_state.chat_messages:
        st.session_state.chat_messages.append({
            "role": "bot",
            "content": f"Hello **{st.session_state.username}**! 👋 I'm MindCare. How are you feeling today?",
            "mood": "", "sentiment": "", "confidence": 0,
        })

    # Render chat messages
    chat_html = '<div class="mc-chat-container">'
    for msg in st.session_state.chat_messages:
        if msg["role"] == "user":
            chat_html += f'<div class="mc-bubble mc-bubble-user">{msg["content"]}</div>'
        else:
            chat_html += f'<div class="mc-bubble mc-bubble-bot">🧠 {msg["content"]}</div>'
    chat_html += '</div>'
    st.markdown(chat_html, unsafe_allow_html=True)

    # Input
    with st.form("chat_form", clear_on_submit=True):
        col1, col2 = st.columns([5, 1])
        with col1:
            user_input = st.text_input(
                "Message", placeholder="Type how you're feeling…",
                label_visibility="collapsed", key="chat_input"
            )
        with col2:
            send = st.form_submit_button("Send ➤", use_container_width=True)

    if send and user_input:
        message = user_input.strip()
        if not message:
            return
        if len(message) > MAX_MESSAGE_LENGTH:
            st.error(f"Message too long. Please keep it under {MAX_MESSAGE_LENGTH} characters.")
            return

        # Add user message to UI
        st.session_state.chat_messages.append({
            "role": "user", "content": message,
            "mood": "", "sentiment": "", "confidence": 0,
        })

        # Safety check
        safety = check_safety(message)
        if safety["is_crisis"] or safety["level"] == "needs_support":
            bot_response = get_safety_response()
            save_chat(message, "Negative", "Sad", 1.0, bot_response,
                      username=st.session_state.username)
            st.session_state.chat_messages.append({
                "role": "bot", "content": bot_response,
                "mood": "Sad", "sentiment": "Negative", "confidence": 1.0,
            })
            st.rerun()
            return

        # Sentiment analysis
        try:
            analysis = analyze_sentiment(message)
            sentiment  = analysis["sentiment"]
            mood       = analysis["mood"]
            confidence = analysis["confidence"]
        except Exception as e:
            logging.error("Sentiment analysis error: %s", e)
            st.error("Sentiment analysis failed. Please try again.")
            return

        # Generate response using per-user context
        try:
            ctx = _get_context()
            ctx.add(role="user", text=message, mood=mood)
            bot_response = generate_response(message, mood, sentiment)
            ctx.add(role="bot", text=bot_response, mood="")
        except Exception as e:
            logging.error("Response generation error: %s", e)
            st.error("Response generation failed. Please try again.")
            return

        # Save to DB (per-user)
        row_id = save_chat(message, sentiment, mood, confidence, bot_response,
                           username=st.session_state.username)

        # Add bot response to UI
        st.session_state.chat_messages.append({
            "role": "bot", "content": bot_response,
            "mood": mood, "sentiment": sentiment, "confidence": confidence,
        })
        st.rerun()

    # Show last analysis
    user_msgs = [m for m in st.session_state.chat_messages if m["role"] == "user" and m.get("mood") != ""]
    bot_msgs  = [m for m in st.session_state.chat_messages if m["role"] == "bot" and m.get("mood")]
    if bot_msgs:
        last = bot_msgs[-1]
        emoji = MOOD_EMOJIS.get(last["mood"], "😐")
        color = MOOD_COLORS.get(last["mood"], "#868e96")
        st.markdown(f"""
        <div class="mc-card" style="margin-top:0.5rem;">
            <strong>Last Analysis:</strong>
            <span class="mc-mood-pill" style="background:{color}22; color:{color};">{emoji} {last['mood']}</span>
            <span class="mc-mood-pill" style="background:{SENTIMENT_COLORS.get(last['sentiment'],'#868e96')}22;
                  color:{SENTIMENT_COLORS.get(last['sentiment'],'#868e96')};">{last['sentiment']}</span>
            <span style="color:var(--text-secondary); font-size:0.85rem; margin-left:8px;">
                Confidence: {last['confidence']:.0%}
            </span>
        </div>
        """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════
#  VIEW: DASHBOARD
# ═══════════════════════════════════════════════
def view_dashboard():
    st.markdown("## 📊 Wellness Dashboard")
    st.markdown('<p style="color:var(--text-secondary);">Your emotional overview — not a clinical assessment.</p>', unsafe_allow_html=True)

    st.markdown("""
    <div class="mc-disclaimer">
        ℹ️ This dashboard shows conversation-based mood estimates only.
        It is NOT a medical or psychological assessment.
    </div>
    """, unsafe_allow_html=True)

    # Fetch user-specific history
    history = get_chat_history(limit=200, username=st.session_state.username)

    if not history:
        st.info("No conversations yet! Start chatting to see your wellness dashboard.")
        if st.button("💬 Start Chatting", key="dash_start"):
            _navigate("chat"); st.rerun()
        return

    # Greeting card
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good morning"
    elif hour < 17:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    st.markdown(f"""
    <div class="mc-card" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
        <div style="display:flex; align-items:center; gap:1rem;">
            <div style="width:50px;height:50px;border-radius:50%;
                        background:linear-gradient(135deg,#7c5cfc,#00d2ff);
                        display:flex;align-items:center;justify-content:center;
                        font-weight:700;font-size:1.3rem;color:#fff;">
                {st.session_state.username[0].upper()}
            </div>
            <div>
                <h3 style="margin:0;">{greeting}, {st.session_state.username}! 👋</h3>
                <p style="color:var(--text-secondary); margin:0; font-size:0.9rem;">
                    You have {len(history)} conversation{'s' if len(history)!=1 else ''} recorded.
                </p>
            </div>
        </div>
        <div style="color:var(--text-secondary); font-size:0.85rem;">
            {datetime.now().strftime("%A, %B %d, %Y")}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Stats
    mood_counts = Counter(r["mood"] for r in history)
    sentiment_counts = Counter(r["sentiment"] for r in history)
    dominant_mood = mood_counts.most_common(1)[0][0] if mood_counts else "Neutral"
    avg_confidence = sum(r["confidence"] for r in history) / len(history)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""
        <div class="mc-stat-card">
            <div class="mc-stat-value">{len(history)}</div>
            <div class="mc-stat-label">Total Conversations</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""
        <div class="mc-stat-card">
            <div class="mc-stat-value">{MOOD_EMOJIS.get(dominant_mood,'😐')} {dominant_mood}</div>
            <div class="mc-stat-label">Dominant Mood</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""
        <div class="mc-stat-card">
            <div class="mc-stat-value">{avg_confidence:.0%}</div>
            <div class="mc-stat-label">Avg Confidence</div>
        </div>""", unsafe_allow_html=True)
    with c4:
        positive_pct = sentiment_counts.get("Positive", 0) / len(history) * 100
        st.markdown(f"""
        <div class="mc-stat-card">
            <div class="mc-stat-value">{positive_pct:.0f}%</div>
            <div class="mc-stat-label">Positive Rate</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("")

    # Two-column: Mood Ring + Sentiment Distribution
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🎯 Mood Ring")
        st.markdown('<p style="color:var(--text-secondary); font-size:0.85rem;">Your dominant emotional state</p>', unsafe_allow_html=True)

        color = MOOD_COLORS.get(dominant_mood, "#868e96")
        emoji = MOOD_EMOJIS.get(dominant_mood, "😐")
        st.markdown(f"""
        <div style="text-align:center; padding:1.5rem 0;">
            <div style="width:140px;height:140px;border-radius:50%;margin:0 auto;
                        background: conic-gradient({color} 0deg, {color}44 360deg);
                        display:flex;align-items:center;justify-content:center;
                        box-shadow: 0 0 40px {color}44;">
                <div style="width:100px;height:100px;border-radius:50%;background:var(--bg-primary);
                            display:flex;align-items:center;justify-content:center;flex-direction:column;">
                    <span style="font-size:2rem;">{emoji}</span>
                    <span style="font-size:0.8rem; color:{color}; font-weight:600;">{dominant_mood}</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Mood legend
        for mood, count in mood_counts.most_common():
            pct = count / len(history) * 100
            mc = MOOD_COLORS.get(mood, "#868e96")
            me = MOOD_EMOJIS.get(mood, "😐")
            st.markdown(f"""
            <div style="display:flex; align-items:center; gap:0.5rem; margin:0.3rem 0; font-size:0.85rem;">
                <div style="width:10px;height:10px;border-radius:50%;background:{mc};"></div>
                <span>{me} {mood}</span>
                <span style="margin-left:auto; color:var(--text-secondary);">{count} ({pct:.0f}%)</span>
            </div>
            """, unsafe_allow_html=True)

    with col2:
        st.markdown("### 📈 Sentiment Distribution")
        st.markdown('<p style="color:var(--text-secondary); font-size:0.85rem;">Conversation mood trends</p>', unsafe_allow_html=True)

        for sentiment in ["Positive", "Negative", "Neutral"]:
            count = sentiment_counts.get(sentiment, 0)
            pct = count / len(history) * 100 if history else 0
            sc = SENTIMENT_COLORS.get(sentiment, "#868e96")
            st.markdown(f"""
            <div style="margin:0.75rem 0;">
                <div style="display:flex; justify-content:space-between; font-size:0.85rem; margin-bottom:4px;">
                    <span>{sentiment}</span>
                    <span style="color:var(--text-secondary);">{count} ({pct:.0f}%)</span>
                </div>
                <div style="background:rgba(255,255,255,0.06); border-radius:6px; height:10px; overflow:hidden;">
                    <div style="width:{pct}%; height:100%; background:{sc}; border-radius:6px;
                                transition: width 0.5s ease;"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    # Weekly activity
    st.markdown("### 🗓️ Weekly Activity")
    st.markdown('<p style="color:var(--text-secondary); font-size:0.85rem;">Conversations per day this week</p>', unsafe_allow_html=True)

    today = datetime.now().date()
    week_start = today - timedelta(days=today.weekday())
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    day_counts = {d: 0 for d in day_names}

    for record in history:
        try:
            rec_date = datetime.strptime(record["timestamp"], "%Y-%m-%d %H:%M:%S").date()
            if week_start <= rec_date <= today:
                day_idx = rec_date.weekday()
                day_counts[day_names[day_idx]] += 1
        except (ValueError, KeyError):
            pass

    max_count = max(day_counts.values()) if any(day_counts.values()) else 1
    cols = st.columns(7)
    for i, (day, count) in enumerate(day_counts.items()):
        with cols[i]:
            height = max(8, int(count / max_count * 80)) if max_count > 0 else 8
            color = "#7c5cfc" if count > 0 else "rgba(255,255,255,0.06)"
            is_today = i == today.weekday()
            border = "2px solid #00d2ff" if is_today else "none"
            st.markdown(f"""
            <div style="text-align:center;">
                <div style="width:100%;height:{height}px;background:{color};border-radius:6px;
                            margin-bottom:6px; border:{border};
                            transition: height 0.3s ease;"></div>
                <div style="font-size:0.75rem;color:{'#00d2ff' if is_today else 'var(--text-secondary)'};">
                    {day}
                </div>
                <div style="font-size:0.8rem;font-weight:600;">{count}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    # Quick actions
    st.markdown("### ⚡ Quick Actions")
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("💬 Start Chatting", key="dash_chat", use_container_width=True):
            _navigate("chat"); st.rerun()
    with c2:
        if st.button("🧘 Breathing Exercise", key="dash_relax", use_container_width=True):
            _navigate("relax"); st.rerun()
    with c3:
        if st.button("📜 View History", key="dash_hist", use_container_width=True):
            _navigate("history"); st.rerun()

    st.markdown("---")

    # Recent moods table
    st.markdown("### 🕐 Recent Mood Estimates")
    st.markdown('<p style="color:var(--text-secondary); font-size:0.85rem;">Latest 10 conversations, newest first</p>', unsafe_allow_html=True)

    recent = history[:10]
    for r in recent:
        mc = MOOD_COLORS.get(r["mood"], "#868e96")
        me = MOOD_EMOJIS.get(r["mood"], "😐")
        sc = SENTIMENT_COLORS.get(r["sentiment"], "#868e96")
        st.markdown(f"""
        <div class="mc-history-card" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
            <div style="flex:1; min-width:200px;">
                <span style="color:var(--text-secondary); font-size:0.78rem;">{r['timestamp']}</span>
                <p style="margin:0.3rem 0 0; font-size:0.9rem;">{r['user_message'][:80]}{'…' if len(r['user_message'])>80 else ''}</p>
            </div>
            <div style="display:flex; gap:0.5rem; align-items:center;">
                <span class="mc-mood-pill" style="background:{mc}22; color:{mc};">{me} {r['mood']}</span>
                <span class="mc-mood-pill" style="background:{sc}22; color:{sc};">{r['sentiment']}</span>
                <span style="color:var(--text-secondary); font-size:0.78rem;">{r['confidence']:.0%}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════
#  VIEW: HISTORY
# ═══════════════════════════════════════════════
def view_history():
    st.markdown("## 📜 Chat History")
    st.markdown('<p style="color:var(--text-secondary);">All your past conversations with MindCare.</p>', unsafe_allow_html=True)

    # Search
    search = st.text_input("🔍 Search conversations", placeholder="Search by message, mood, or sentiment...", key="hist_search")

    history = get_chat_history(limit=200, username=st.session_state.username)

    if not history:
        st.info("No conversations yet! Start chatting to build your history.")
        if st.button("💬 Start Chatting", key="hist_start"):
            _navigate("chat"); st.rerun()
        return

    # Filter
    if search:
        search_lower = search.lower()
        history = [r for r in history if
                   search_lower in r["user_message"].lower() or
                   search_lower in r["bot_response"].lower() or
                   search_lower in r["mood"].lower() or
                   search_lower in r["sentiment"].lower()]

    if not history:
        st.warning("No conversations match your search.")
        return

    st.markdown(f'<p style="color:var(--text-secondary); font-size:0.85rem;">Showing {len(history)} conversation{"s" if len(history)!=1 else ""}</p>', unsafe_allow_html=True)

    for r in history:
        mc = MOOD_COLORS.get(r["mood"], "#868e96")
        me = MOOD_EMOJIS.get(r["mood"], "😐")
        sc = SENTIMENT_COLORS.get(r["sentiment"], "#868e96")
        st.markdown(f"""
        <div class="mc-history-card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.6rem; flex-wrap:wrap; gap:0.3rem;">
                <span style="color:var(--text-secondary); font-size:0.78rem;">🕐 {r['timestamp']}</span>
                <div>
                    <span class="mc-mood-pill" style="background:{mc}22; color:{mc};">{me} {r['mood']}</span>
                    <span class="mc-mood-pill" style="background:{sc}22; color:{sc};">{r['sentiment']}</span>
                    <span style="color:var(--text-secondary); font-size:0.78rem;">Conf: {r['confidence']:.0%}</span>
                </div>
            </div>
            <div style="margin-bottom:0.5rem;">
                <strong style="color:var(--accent); font-size:0.8rem;">YOU:</strong>
                <span style="font-size:0.9rem;"> {r['user_message']}</span>
            </div>
            <div>
                <strong style="color:#00d2ff; font-size:0.8rem;">🧠 MINDCARE:</strong>
                <span style="font-size:0.9rem; color:var(--text-secondary);"> {r['bot_response']}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════
#  VIEW: RELAX & BREATHE
# ═══════════════════════════════════════════════
def view_relax():
    st.markdown("## 🧘 Relax & Breathe")
    st.markdown('<p style="color:var(--text-secondary);">A simple guided breathing exercise to calm your mind.</p>', unsafe_allow_html=True)

    st.markdown("""
    <div class="mc-disclaimer">
        ℹ️ This is a relaxation exercise, not medical treatment. Stop if you feel uncomfortable.
    </div>
    """, unsafe_allow_html=True)

    # Pattern info
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div class="mc-stat-card">
            <div class="mc-stat-value" style="font-size:1.3rem;">4s</div>
            <div class="mc-stat-label">Breathe In</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class="mc-stat-card">
            <div class="mc-stat-value" style="font-size:1.3rem;">4s</div>
            <div class="mc-stat-label">Hold</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div class="mc-stat-card">
            <div class="mc-stat-value" style="font-size:1.3rem;">6s</div>
            <div class="mc-stat-label">Breathe Out</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("")

    # Initialize breathing state
    if "breathing_active" not in st.session_state:
        st.session_state.breathing_active = False
    if "breath_cycles" not in st.session_state:
        st.session_state.breath_cycles = 0
    if "breath_total_cycles" not in st.session_state:
        st.session_state.breath_total_cycles = 3

    # Cycle selector
    st.session_state.breath_total_cycles = st.selectbox(
        "Number of cycles",
        [3, 5, 7, 10],
        index=0,
        key="cycle_select"
    )

    # Start/Reset buttons
    c1, c2 = st.columns(2)
    with c1:
        start = st.button("▶ Start Breathing", key="breath_start", use_container_width=True)
    with c2:
        reset = st.button("↺ Reset", key="breath_reset", use_container_width=True)

    if reset:
        st.session_state.breathing_active = False
        st.session_state.breath_cycles = 0
        st.rerun()

    if start:
        st.session_state.breathing_active = True
        st.session_state.breath_cycles = 0

    # Breathing animation
    if st.session_state.breathing_active:
        total = st.session_state.breath_total_cycles
        cycle_placeholder = st.empty()
        circle_placeholder = st.empty()
        phase_placeholder = st.empty()
        countdown_placeholder = st.empty()
        progress_placeholder = st.empty()

        for cycle in range(total):
            cycle_placeholder.markdown(
                f'<p style="text-align:center; color:var(--text-secondary);">Cycle {cycle+1} of {total}</p>',
                unsafe_allow_html=True
            )

            # INHALE — 4 seconds
            circle_placeholder.markdown(
                '<div class="mc-breath-circle mc-breath-inhale">🌬️</div>',
                unsafe_allow_html=True
            )
            phase_placeholder.markdown(
                '<h3 style="text-align:center; color:#7c5cfc;">Breathe In…</h3>',
                unsafe_allow_html=True
            )
            for sec in range(4, 0, -1):
                countdown_placeholder.markdown(
                    f'<p style="text-align:center; font-size:2rem; font-weight:700;">{sec}</p>',
                    unsafe_allow_html=True
                )
                time.sleep(1)

            # HOLD — 4 seconds
            circle_placeholder.markdown(
                '<div class="mc-breath-circle mc-breath-hold">✋</div>',
                unsafe_allow_html=True
            )
            phase_placeholder.markdown(
                '<h3 style="text-align:center; color:#fcc419;">Hold…</h3>',
                unsafe_allow_html=True
            )
            for sec in range(4, 0, -1):
                countdown_placeholder.markdown(
                    f'<p style="text-align:center; font-size:2rem; font-weight:700;">{sec}</p>',
                    unsafe_allow_html=True
                )
                time.sleep(1)

            # EXHALE — 6 seconds
            circle_placeholder.markdown(
                '<div class="mc-breath-circle mc-breath-exhale">🍃</div>',
                unsafe_allow_html=True
            )
            phase_placeholder.markdown(
                '<h3 style="text-align:center; color:#51cf66;">Breathe Out…</h3>',
                unsafe_allow_html=True
            )
            for sec in range(6, 0, -1):
                countdown_placeholder.markdown(
                    f'<p style="text-align:center; font-size:2rem; font-weight:700;">{sec}</p>',
                    unsafe_allow_html=True
                )
                time.sleep(1)

            st.session_state.breath_cycles = cycle + 1
            progress_placeholder.progress((cycle + 1) / total)

        # Done
        circle_placeholder.markdown(
            '<div class="mc-breath-circle mc-breath-idle">🌿</div>',
            unsafe_allow_html=True
        )
        phase_placeholder.markdown(
            '<h3 style="text-align:center; color:#51cf66;">Session Complete! 🎉</h3>',
            unsafe_allow_html=True
        )
        countdown_placeholder.empty()
        st.session_state.breathing_active = False

        st.success(f"Well done! You completed {total} breathing cycle{'s' if total > 1 else ''}. 🌟")

        st.balloons()
    else:
        # Idle state
        st.markdown(
            '<div class="mc-breath-circle mc-breath-idle">🌿</div>',
            unsafe_allow_html=True
        )
        st.markdown(
            '<p style="text-align:center; color:var(--text-secondary);">Press Start to begin your breathing exercise.</p>',
            unsafe_allow_html=True
        )

    if st.session_state.breath_cycles > 0 and not st.session_state.breathing_active:
        st.markdown(
            f'<p style="text-align:center; color:var(--text-secondary);">Completed cycles: {st.session_state.breath_cycles}</p>',
            unsafe_allow_html=True
        )


# ═══════════════════════════════════════════════
#  MAIN ROUTER
# ═══════════════════════════════════════════════
def main():
    _init_session()
    inject_global_css()

    page = st.session_state.page

    # Public pages (no login required)
    if page == "landing" and not st.session_state.logged_in:
        page_landing()
        return
    if page == "register" and not st.session_state.logged_in:
        page_register()
        return
    if page == "login" and not st.session_state.logged_in:
        page_login()
        return

    # If not logged in but trying to access a protected page
    if not st.session_state.logged_in:
        _navigate("landing")
        st.rerun()
        return

    # Logged-in pages
    render_sidebar()

    if page == "chat":
        view_chat()
    elif page == "dashboard":
        view_dashboard()
    elif page == "history":
        view_history()
    elif page == "relax":
        view_relax()
    else:
        _navigate("chat")
        st.rerun()


if __name__ == "__main__":
    main()
