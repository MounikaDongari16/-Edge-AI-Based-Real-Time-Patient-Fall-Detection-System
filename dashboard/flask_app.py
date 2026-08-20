"""
Lightweight Flask dashboard — replaces Streamlit for low-spec machines.
Run: python dashboard/flask_app.py
Then open: http://localhost:5000
"""
import os, sys, json, csv
from datetime import datetime
from flask import Flask, render_template, request, session, redirect, url_for, jsonify, send_file

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import SUPABASE_URL, SUPABASE_KEY, SUPABASE_ENABLED

app = Flask(__name__)
app.secret_key = "fall_detect_2026_secret"   # change this if deploying

BASE_DIR        = os.path.join(os.path.dirname(__file__), "..")
LOG_FILE        = os.path.join(BASE_DIR, "logs", "fall_events.csv")
FRAME_PATH      = os.path.join(BASE_DIR, "logs", "latest_frame.jpg")
LIVE_STATS_PATH = os.path.join(BASE_DIR, "logs", "live_stats.json")

# ── Supabase helper ───────────────────────────────────────────────────────────
_supabase = None
def get_supabase():
    global _supabase
    if _supabase is None and SUPABASE_ENABLED:
        try:
            from supabase import create_client
            _supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        except Exception as e:
            print(f"Supabase error: {e}")
    return _supabase

# ── Auth routes ───────────────────────────────────────────────────────────────
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        client = get_supabase()
        if client:
            try:
                res = client.auth.sign_in_with_password({"email": email, "password": password})
                session["user_email"] = res.user.email
                return redirect(url_for("dashboard"))
            except Exception as e:
                error = "Invalid email or password."
        else:
            error = "Cannot connect to Supabase."
    return render_template("login.html", error=error)

@app.route("/signup", methods=["GET", "POST"])
def signup():
    error, success = None, None
    if request.method == "POST":
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        confirm  = request.form.get("confirm", "").strip()
        if password != confirm:
            error = "Passwords do not match."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        else:
            client = get_supabase()
            if client:
                try:
                    client.auth.sign_up({"email": email, "password": password})
                    success = "Account created! Check your email, then sign in."
                except Exception as e:
                    error = str(e)
            else:
                error = "Cannot connect to Supabase."
    return render_template("signup.html", error=error, success=success)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ── Dashboard ─────────────────────────────────────────────────────────────────
@app.route("/")
def dashboard():
    if "user_email" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html", user_email=session["user_email"])

# ── API endpoints (polled by JavaScript) ─────────────────────────────────────
@app.route("/api/stats")
def api_stats():
    if "user_email" not in session:
        return jsonify({"error": "unauthorized"}), 401

    # Live stats from JSON
    live = {"active_person_count": 0, "room_id": "—", "last_updated": "—"}
    if os.path.exists(LIVE_STATS_PATH):
        try:
            with open(LIVE_STATS_PATH) as f:
                live = json.load(f)
        except Exception:
            pass

    # Fall count from CSV
    fall_count = 0
    events     = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            rows.reverse()   # newest first
            fall_count = sum(1 for r in rows if r.get("status") == "Fall Detected")
            events = rows[:50]   # last 50 events for table
        except Exception:
            pass

    return jsonify({
        "fall_count":    fall_count,
        "persons":       live.get("active_person_count", 0),
        "room_id":       live.get("room_id", "—"),
        "last_updated":  live.get("last_updated", "—"),
        "events":        events,
        "server_time":   datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })

@app.route("/api/frame")
def api_frame():
    if "user_email" not in session:
        return "", 401
    if os.path.exists(FRAME_PATH):
        return send_file(FRAME_PATH, mimetype="image/jpeg")
    return "", 404

if __name__ == "__main__":
    print("Flask dashboard running at http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
