import streamlit as st
import pandas as pd
import json
import os
import time
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from PIL import Image
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import SUPABASE_URL, SUPABASE_KEY, SUPABASE_ENABLED

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Fall Detection Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Premium CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    /* Hide Streamlit default elements */
    #MainMenu, footer, header { visibility: hidden; }
    .stDeployButton { display: none; }

    /* Background */
    .main .block-container { background: #080c14; padding-top: 1.5rem; }
    section[data-testid="stSidebar"] { background: #0d1117 !important; border-right: 1px solid #1c2333; }

    /* Header banner */
    .dash-header {
        background: linear-gradient(135deg, #0f1923 0%, #111827 50%, #0a1628 100%);
        border: 1px solid #1e3a5f;
        border-radius: 16px;
        padding: 24px 32px;
        margin-bottom: 24px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .dash-title {
        font-size: 1.8rem; font-weight: 800;
        background: linear-gradient(90deg, #4c9fff, #a78bfa);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .dash-sub { color: #4b5563; font-size: 0.82rem; margin-top: 4px; }
    .live-badge {
        display: inline-flex; align-items: center; gap: 6px;
        background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.3);
        color: #10b981; padding: 6px 14px; border-radius: 20px;
        font-size: 0.8rem; font-weight: 600;
    }
    .live-dot {
        width: 8px; height: 8px; border-radius: 50%;
        background: #10b981; animation: pulse 1.5s infinite;
        display: inline-block;
    }
    @keyframes pulse { 0%,100%{opacity:1;} 50%{opacity:0.3;} }

    /* Metric cards */
    .metric-card {
        background: linear-gradient(145deg, #0d1117, #111827);
        border: 1px solid #1c2333;
        border-radius: 14px;
        padding: 22px 18px;
        text-align: center;
        margin-bottom: 12px;
        transition: border-color 0.2s;
        position: relative;
        overflow: hidden;
    }
    .metric-card::before {
        content: '';
        position: absolute; top: 0; left: 0; right: 0;
        height: 2px;
    }
    .metric-card.fall::before   { background: linear-gradient(90deg,#ff4c4c,#ff7c7c); }
    .metric-card.room::before   { background: linear-gradient(90deg,#fbbf24,#f59e0b); }
    .metric-card.person::before { background: linear-gradient(90deg,#10b981,#34d399); }

    .metric-value { font-size: 2.6rem; font-weight: 800; margin: 0; line-height: 1.1; }
    .metric-label { font-size: 0.82rem; color: #6b7280; margin-top: 6px; letter-spacing: 0.03em; }
    .fall-value   { color: #ff4c4c; }
    .normal-value { color: #10b981; }
    .room-value   { color: #fbbf24; }

    /* Camera box */
    .cam-wrapper {
        border: 1px solid #1c2333;
        border-radius: 14px;
        overflow: hidden;
        background: #080c14;
    }
    .cam-title {
        font-size: 0.85rem; font-weight: 600;
        color: #6b7280;
        padding: 12px 16px;
        border-bottom: 1px solid #1c2333;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }

    /* Section headings */
    .section-title {
        font-size: 0.75rem; font-weight: 700;
        color: #4b5563;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 12px;
        margin-top: 24px;
    }

    /* Sidebar */
    .sidebar-logo {
        font-size: 1.1rem; font-weight: 800;
        background: linear-gradient(90deg, #4c9fff, #a78bfa);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        margin-bottom: 4px;
    }
    .sidebar-user { font-size: 0.78rem; color: #4b5563; }

    /* Login card */
    .login-card {
        max-width: 420px; margin: 60px auto;
        background: linear-gradient(145deg, #0d1117, #111827);
        border: 1px solid #1c2333; border-radius: 16px; padding: 40px;
    }
    .login-title { font-size: 1.8rem; font-weight:800; color:#fff; text-align:center; margin-bottom:4px; }
    .login-sub   { color:#4b5563; text-align:center; margin-bottom:24px; font-size:0.88rem; }

    /* Empty/status message */
    .status-pill {
        background: rgba(16,185,129,0.08);
        border: 1px solid rgba(16,185,129,0.2);
        border-radius: 10px;
        padding: 16px 20px;
        color: #6b7280;
        font-size: 0.88rem;
        text-align: center;
    }

    /* Dataframe */
    div[data-testid="stDataFrame"] { border-radius: 10px; overflow: hidden; }

    /* Warnings suppressed */
    div[data-testid="stWarning"] { display: none !important; }
</style>
""", unsafe_allow_html=True)

# ── Supabase client ───────────────────────────────────────────────────────────
@st.cache_resource
def get_supabase():
    try:
        from supabase import create_client
        return create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception:
        return None

# ── Session state ─────────────────────────────────────────────────────────────
for key, val in [("authenticated", False), ("user_email", ""), ("access_token", None), ("auth_mode", "login")]:
    if key not in st.session_state:
        st.session_state[key] = val

# ── LOGIN PAGE ────────────────────────────────────────────────────────────────
def show_login():
    col_l, col_c, col_r = st.columns([1, 2, 1])
    with col_c:
        if st.session_state.auth_mode == "login":
            st.markdown("""
            <div class="login-card">
                <div class="login-title">🏥 Fall Detection</div>
                <div class="login-sub">Sign in to access the monitoring dashboard</div>
            </div>
            """, unsafe_allow_html=True)
            with st.form("login_form"):
                email    = st.text_input("Gmail", placeholder="you@gmail.com")
                password = st.text_input("Password", type="password", placeholder="••••••••",
                                         autocomplete="current-password")
                submit   = st.form_submit_button("Sign In", use_container_width=True, type="primary")

            if submit:
                if not email or not password:
                    st.error("Please enter email and password.")
                else:
                    client = get_supabase()
                    if client:
                        try:
                            res = client.auth.sign_in_with_password({"email": email, "password": password})
                            st.session_state.authenticated = True
                            st.session_state.user_email    = res.user.email
                            st.session_state.access_token  = res.session.access_token
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Login failed: {e}")
                    else:
                        st.error("Cannot connect to Supabase.")

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Don't have an account? Sign Up", use_container_width=True):
                st.session_state.auth_mode = "signup"
                st.rerun()

        else:
            st.markdown("""
            <div class="login-card">
                <div class="login-title">🏥 Create Account</div>
                <div class="login-sub">Register to access the dashboard</div>
            </div>
            """, unsafe_allow_html=True)
            with st.form("signup_form"):
                email    = st.text_input("Gmail", placeholder="you@gmail.com")
                password = st.text_input("Password", type="password", placeholder="Min 6 characters")
                confirm  = st.text_input("Confirm Password", type="password", placeholder="Repeat password")
                submit   = st.form_submit_button("Create Account", use_container_width=True, type="primary")

            if submit:
                if not email or not password:
                    st.error("Please fill in all fields.")
                elif password != confirm:
                    st.error("Passwords do not match.")
                elif len(password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    client = get_supabase()
                    if client:
                        try:
                            client.auth.sign_up({"email": email, "password": password})
                            st.success("✅ Account created! Check your email, then sign in.")
                            st.session_state.auth_mode = "login"
                        except Exception as e:
                            st.error(f"❌ Sign up failed: {e}")
                    else:
                        st.error("Cannot connect to Supabase.")

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Already have an account? Sign In", use_container_width=True):
                st.session_state.auth_mode = "login"
                st.rerun()

# ── DASHBOARD ─────────────────────────────────────────────────────────────────
LOG_FILE        = os.path.join(os.path.dirname(__file__), "..", "logs", "fall_events.csv")
FRAME_PATH      = os.path.join(os.path.dirname(__file__), "..", "logs", "latest_frame.jpg")
LIVE_STATS_PATH = os.path.join(os.path.dirname(__file__), "..", "logs", "live_stats.json")

@st.cache_data(ttl=5)
def load_data():
    if not os.path.exists(LOG_FILE):
        return pd.DataFrame(columns=["timestamp","room_id","person_id","status"])
    try:
        df = pd.read_csv(LOG_FILE)
        df.columns = df.columns.str.strip()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        return df.sort_values("timestamp", ascending=False)
    except Exception:
        return pd.DataFrame(columns=["timestamp","room_id","person_id","status"])

def load_live_stats():
    if not os.path.exists(LIVE_STATS_PATH):
        return {"active_person_count": 0, "room_id": "—", "active_persons": [], "last_updated": "—", "supabase_enabled": False}
    try:
        with open(LIVE_STATS_PATH) as f:
            return json.load(f)
    except Exception:
        return {"active_person_count": 0, "room_id": "—", "active_persons": [], "last_updated": "—", "supabase_enabled": False}

def show_dashboard():
    with st.sidebar:
        st.markdown('<div class="sidebar-logo">🏥 Fall Detection</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="sidebar-user">👤 {st.session_state.user_email}</div>', unsafe_allow_html=True)
        st.divider()

        auto_refresh = st.toggle("Auto Refresh (5s)", value=True)
        st.button("🔄 Refresh Now", use_container_width=True)
        st.divider()

        st.markdown("**Filter Options**")
        room_filter   = st.text_input("Room ID",   placeholder="e.g. ROOM_101")
        person_filter = st.text_input("Person ID", placeholder="e.g. Person_1")
        time_window   = st.selectbox("Time Window", ["All Time","Last 1 Hour","Last 24 Hours","Last 7 Days"])
        st.divider()

        live = load_live_stats()
        if live.get("supabase_enabled"):
            st.success("☁️ Supabase: Connected")
        else:
            st.warning("☁️ Supabase: Disabled")
        st.caption("🔒 Metadata only — no video transmitted.")
        st.divider()

        if st.button("🚪 Sign Out", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.user_email    = ""
            st.session_state.access_token  = None
            try:
                get_supabase().auth.sign_out()
            except Exception:
                pass
            st.rerun()

    # ── Load & filter ─────────────────────────────────────────────────────────
    df = load_data()
    filtered = df.copy()
    if room_filter:
        filtered = filtered[filtered["room_id"].str.contains(room_filter, case=False, na=False)]
    if person_filter:
        filtered = filtered[filtered["person_id"].str.contains(person_filter, case=False, na=False)]
    now_dt = datetime.now()
    if time_window == "Last 1 Hour":
        filtered = filtered[filtered["timestamp"] >= now_dt - timedelta(hours=1)]
    elif time_window == "Last 24 Hours":
        filtered = filtered[filtered["timestamp"] >= now_dt - timedelta(days=1)]
    elif time_window == "Last 7 Days":
        filtered = filtered[filtered["timestamp"] >= now_dt - timedelta(days=7)]

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="dash-header">
        <div>
            <div class="dash-title">Edge AI Fall Detection</div>
            <div class="dash-sub">Real-time patient monitoring · {datetime.now().strftime('%d %b %Y, %H:%M')}</div>
        </div>
        <div class="live-badge"><span class="live-dot"></span> LIVE MONITORING</div>
    </div>
    """, unsafe_allow_html=True)

    # ── Camera + KPIs ─────────────────────────────────────────────────────────
    cam_col, kpi_col = st.columns([3, 2])
    fall_events  = len(filtered[filtered["status"] == "Fall Detected"]) if not filtered.empty else 0
    live_persons = live.get("active_person_count", 0)
    live_room    = live.get("room_id", "—")
    live_updated = live.get("last_updated", "—")

    with cam_col:
        st.markdown('<div class="cam-wrapper">', unsafe_allow_html=True)
        st.markdown('<div class="cam-title">📷 Live Camera Feed</div>', unsafe_allow_html=True)
        if os.path.exists(FRAME_PATH):
            try:
                img = Image.open(FRAME_PATH)
                st.image(img, use_column_width=True)
            except Exception:
                st.info("📡 Starting camera feed...")
        else:
            st.info("📡 No feed yet — run `python app.py` in a terminal.")
        st.markdown('</div>', unsafe_allow_html=True)

    with kpi_col:
        st.markdown('<div class="section-title">📊 Live Statistics</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="metric-card fall">
            <div class="metric-value fall-value">{fall_events}</div>
            <div class="metric-label">🚨 Fall Events Detected</div>
        </div>
        <div class="metric-card room">
            <div class="metric-value room-value">{live_room}</div>
            <div class="metric-label">🏠 Room Monitored</div>
        </div>
        <div class="metric-card person">
            <div class="metric-value normal-value">{live_persons}</div>
            <div class="metric-label">👤 Persons In Frame</div>
        </div>
        """, unsafe_allow_html=True)
        st.caption(f"🟢 Live · Last seen: {live_updated}")

    # ── Charts & Events ───────────────────────────────────────────────────────
    if not filtered.empty:
        st.markdown("<br>", unsafe_allow_html=True)
        col_left, col_right = st.columns([2, 1])

        with col_left:
            st.markdown('<div class="section-title">📅 Events Over Time</div>', unsafe_allow_html=True)
            tdf = filtered.copy()
            tdf["hour"] = tdf["timestamp"].dt.floor("H")
            tg = tdf.groupby("hour").size().reset_index(name="count")
            fig = px.area(tg, x="hour", y="count", color_discrete_sequence=["#4c9fff"])
            fig.update_layout(
                plot_bgcolor="#0d1117", paper_bgcolor="#0d1117", font_color="#6b7280",
                margin=dict(l=10,r=10,t=10,b=10),
                xaxis=dict(gridcolor="#1c2333", title=""), yaxis=dict(gridcolor="#1c2333", title="")
            )
            fig.update_traces(fillcolor="rgba(76,159,255,0.15)", line_color="#4c9fff")
            st.plotly_chart(fig, use_container_width=True)

        with col_right:
            st.markdown('<div class="section-title">👤 Events by Person</div>', unsafe_allow_html=True)
            pc = filtered.groupby("person_id").size().reset_index(name="count")
            fig2 = px.bar(pc.head(10), x="count", y="person_id", orientation="h",
                          color="count", color_continuous_scale=["#4c9fff","#ff4c4c"])
            fig2.update_layout(
                plot_bgcolor="#0d1117", paper_bgcolor="#0d1117", font_color="#6b7280",
                margin=dict(l=10,r=10,t=10,b=10),
                yaxis=dict(autorange="reversed"), coloraxis_showscale=False
            )
            st.plotly_chart(fig2, use_container_width=True)

        st.markdown('<div class="section-title">📋 Recent Events Log</div>', unsafe_allow_html=True)
        def highlight_fall(row):
            return ["background-color: rgba(255,76,76,0.12)"] * len(row) if row["status"] == "Fall Detected" else [""] * len(row)
        disp = filtered.head(100).copy()
        disp["timestamp"] = disp["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
        st.dataframe(disp.style.apply(highlight_fall, axis=1), use_container_width=True, hide_index=True)

        csv_data = filtered.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Download CSV", csv_data, "fall_events.csv", "text/csv")

    # ── Auto-refresh ──────────────────────────────────────────────────────────
    if auto_refresh:
        time.sleep(5)
        st.cache_data.clear()
        st.rerun()

# ── ROUTER ────────────────────────────────────────────────────────────────────
if st.session_state.authenticated:
    show_dashboard()
else:
    show_login()
