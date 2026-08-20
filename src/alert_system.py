import csv
import os
import json
import time
import threading
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from config import LOG_FILE, ROOM_ID, ALERT_COOLDOWN
from config import SUPABASE_ENABLED, SUPABASE_URL, SUPABASE_KEY, SUPABASE_TABLE
from config import EMAIL_ENABLED, EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVER, EMAIL_SMTP_HOST, EMAIL_SMTP_PORT

try:
    import winsound
    BEEP_AVAILABLE = True
except ImportError:
    BEEP_AVAILABLE = False   # Non-Windows fallback

LIVE_STATS_FILE = "logs/live_stats.json"

# ── Supabase client (lazy init) ───────────────────────────────────────────────
_supabase_client = None

def _get_supabase():
    global _supabase_client
    if _supabase_client is None and SUPABASE_ENABLED:
        try:
            from supabase import create_client
            _supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
            print("✅ Supabase connected successfully.")
        except Exception as e:
            print(f"⚠️  Supabase connection failed: {e}")
    return _supabase_client


class AlertSystem:
    def __init__(self, log_file=LOG_FILE):
        self.log_file = log_file
        self._ensure_log_file()
        self.last_log_times  = {}   # person_id -> last normal-log timestamp
        self.last_fall_times = {}   # person_id -> last fall-log timestamp
        self.active_persons  = set()
        self.session_start   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _ensure_log_file(self):
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
        if not os.path.exists(self.log_file):
            with open(self.log_file, 'w', newline='') as f:
                csv.writer(f).writerow(['timestamp', 'room_id', 'person_id', 'status'])

    # ── Public API ────────────────────────────────────────────────────────────

    def log_event(self, person_id, status):
        """Log detection events. Falls trigger immediate logging + Supabase push."""
        current_time = time.time()
        self.active_persons.add(person_id)

        if status == "Fall Detected":
            last_fall = self.last_fall_times.get(person_id, 0)
            if current_time - last_fall < ALERT_COOLDOWN:
                self._write_live_stats()
                return
            self.last_fall_times[person_id] = current_time
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._write_csv(person_id, status, timestamp)
            self._push_supabase(person_id, status, timestamp)
            self._play_beep()
            self._send_email(person_id, timestamp)  # 📧 Email alert
            print(f"🚨 FALL ALERT: {person_id} | Room: {ROOM_ID} | {timestamp}")

        elif status in ("Normal Activity", "No Person Detected"):
            # Throttle: log at most once every 5 seconds per person
            last_log = self.last_log_times.get(person_id, 0)
            if current_time - last_log < 5.0:
                self._write_live_stats()
                return
            self.last_log_times[person_id] = current_time
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._write_csv(person_id, status, timestamp)

        self._write_live_stats()

    def reset_active_persons(self, current_ids):
        """Called every frame to refresh the live person set."""
        self.active_persons = set(current_ids)
        self._write_live_stats()

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _play_beep(self):
        """Play 3 urgent beeps in a background thread (Windows only)."""
        def _beep():
            if BEEP_AVAILABLE:
                for _ in range(3):
                    winsound.Beep(1200, 400)
                    time.sleep(0.15)
        threading.Thread(target=_beep, daemon=True).start()

    def _send_email(self, person_id, timestamp):
        """Send fall alert email via Gmail SMTP in a background thread."""
        if not EMAIL_ENABLED:
            return

        def _email():
            try:
                subject = f"🚨 Fall Detected | {ROOM_ID} | {timestamp}"
                body = f"""⚠️ FALL ALERT — Edge AI Fall Detection System

📍 Room     : {ROOM_ID}
👤 Person   : {person_id}
🕐 Time     : {timestamp}
📊 Status   : Fall Detected

Please check on the patient immediately.

— Automated Alert from Fall Detection System"""

                msg = MIMEMultipart()
                msg["From"]    = EMAIL_SENDER
                msg["To"]      = EMAIL_RECEIVER
                msg["Subject"] = subject
                msg.attach(MIMEText(body, "plain"))

                with smtplib.SMTP(EMAIL_SMTP_HOST, EMAIL_SMTP_PORT) as server:
                    server.starttls()
                    server.login(EMAIL_SENDER, EMAIL_PASSWORD)
                    server.sendmail(EMAIL_SENDER, EMAIL_RECEIVER, msg.as_string())

                print(f"📧 Email sent to {EMAIL_RECEIVER}")
            except Exception as e:
                print(f"⚠️  Email send failed: {e}")

        threading.Thread(target=_email, daemon=True).start()

    def _write_csv(self, person_id, status, timestamp=None):
        if timestamp is None:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(self.log_file, 'a', newline='') as f:
            csv.writer(f).writerow([timestamp, ROOM_ID, person_id, status])

    def _push_supabase(self, person_id, status, timestamp):
        """Push fall alert metadata to Supabase (metadata only — no video)."""
        if not SUPABASE_ENABLED:
            return
        client = _get_supabase()
        if client is None:
            return
        try:
            payload = {
                "timestamp": timestamp,
                "room_id":   ROOM_ID,
                "person_id": person_id,
                "status":    status,
            }
            client.table(SUPABASE_TABLE).insert(payload).execute()
            print(f"☁️  Supabase: event pushed → {payload}")
        except Exception as e:
            print(f"⚠️  Supabase push failed: {e}")

    def _write_live_stats(self):
        """Write real-time snapshot JSON for the Streamlit dashboard."""
        try:
            os.makedirs("logs", exist_ok=True)
            stats = {
                "active_persons":      list(self.active_persons),
                "active_person_count": len(self.active_persons),
                "room_id":             ROOM_ID,
                "last_updated":        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "session_start":       self.session_start,
                "supabase_enabled":    SUPABASE_ENABLED,
            }
            with open(LIVE_STATS_FILE, 'w') as f:
                json.dump(stats, f)
        except Exception:
            pass

    # ── Legacy placeholder kept for compatibility ─────────────────────────────
    def send_cloud_alert(self, person_id, status, timestamp):
        self._push_supabase(person_id, status, timestamp)
