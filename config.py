import os

# Camera Settings
WEBCAM_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# Fall Detection thresholds
FALL_ANGLE_THRESHOLD = 60  # Degrees from vertical
FALL_DROP_THRESHOLD = 0.05  # Change in hip Y coordinate (normalized)
FALL_TIME_THRESHOLD = 2.0  # Seconds

# Logging Settings
LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "fall_events.csv")
ROOM_ID = "ROOM_101"

# Visualization Settings
POSE_CONNECTIONS_COLOR = (0, 255, 0)
POSE_LANDMARK_COLOR = (255, 0, 0)
TEXT_COLOR_NORMAL = (0, 255, 0)
TEXT_COLOR_FALL = (0, 0, 255)
TEXT_COLOR_NONE = (0, 255, 255)


# Detector Settings (RT-DETR) — runs in background thread
DETECTOR_MODEL_PATH = "rtdetr-l.pt"   # auto-downloaded on first run
DETECTOR_CONFIDENCE = 0.5
PERSON_CLASS_ID     = 0               # COCO person class

# Alert Cooldown
ALERT_COOLDOWN = 5  # Seconds per person



# ─────────────────────────────────────────────────────────────────────────────
# Supabase Configuration
# ─────────────────────────────────────────────────────────────────────────────
# 1. Go to https://supabase.com and create a free project.
# 2. In your project, go to Settings > API and copy:
#    - Project URL  -> paste as SUPABASE_URL
#    - anon/public key -> paste as SUPABASE_KEY
# 3. In the SQL Editor, create the table with:
#    CREATE TABLE fall_events (
#        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
#        timestamp TEXT,
#        room_id TEXT,
#        person_id TEXT,
#        status TEXT,
#        created_at TIMESTAMPTZ DEFAULT NOW()
#    );
#    Then enable Row Level Security and add a policy to allow inserts from anon.
# ─────────────────────────────────────────────────────────────────────────────
SUPABASE_ENABLED = True           # Set to True once you fill in URL and KEY

SUPABASE_URL     = "https://cjjjuuzubyaqoswgfsiv.supabase.co"
SUPABASE_KEY     = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImNqamp1dXp1YnlhcW9zd2dmc2l2Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzE0Nzc0MDEsImV4cCI6MjA4NzA1MzQwMX0.8GC3MnYGqkLgCSkIMcZAT1TUzb9g8e3M-U3pp7pFFlw"
SUPABASE_ENABLED = os.getenv("SUPABASE_ENABLED", "false").lower() == "true"
SUPABASE_URL     = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY     = os.getenv("SUPABASE_KEY", "")
SUPABASE_TABLE   = os.getenv("SUPABASE_TABLE", "fall_events")
# ─────────────────────────────────────────────────────────────────────────────
# HOW TO SET UP:
# 1. Go to your Google Account → Security → 2-Step Verification (enable it)
# 2. Then go to: https://myaccount.google.com/apppasswords
# 3. Create an App Password → select "Mail" → copy the 16-character password
# 4. Paste it as EMAIL_PASSWORD below (NOT your regular Gmail password)
# ─────────────────────────────────────────────────────────────────────────────
EMAIL_ENABLED   = False                        # Set to True after filling below
EMAIL_SENDER    = "your_gmail@gmail.com"       # Gmail you send FROM
EMAIL_PASSWORD  = "xxxx xxxx xxxx xxxx"        # 16-char App Password from Google
EMAIL_RECEIVER  = "caregiver_email@gmail.com"  # Email to receive fall alerts
EMAIL_SMTP_HOST = "smtp.gmail.com"
EMAIL_SMTP_PORT = 587
