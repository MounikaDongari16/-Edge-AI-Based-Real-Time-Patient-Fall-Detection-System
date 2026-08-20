import time
import numpy as np
from src.utils import calculate_angle, get_distance
from config import FALL_ANGLE_THRESHOLD, FALL_DROP_THRESHOLD, FALL_TIME_THRESHOLD

# Minimum landmark visibility required to trust the reading
VISIBILITY_MIN = 0.70   # Raised from 0.5 — reject weak detections
# Minimum number of consecutive frames person must be "horizontal" before a fall is confirmed
MIN_HORIZONTAL_FRAMES = 5

class PersonState:
    def __init__(self):
        self.horizontal_start_time  = None
        self.horizontal_frame_count = 0     # must be horizontal for N frames too
        self.last_hip_y             = None
        self.is_falling             = False


class FallDetector:
    def __init__(self):
        self.person_states = {}

    def check_fall(self, person_id, landmarks):
        """
        Determines the status of a person.
        Returns: "Normal Activity" | "Fall Detected" | "No Person Detected"
        """
        if person_id not in self.person_states:
            self.person_states[person_id] = PersonState()

        state = self.person_states[person_id]

        # ── No landmarks ──────────────────────────────────────────────────────
        if landmarks is None:
            self._reset_state(state)
            return "No Person Detected"

        # Key landmark IDs (MediaPipe)
        # 11: left_shoulder, 12: right_shoulder
        # 23: left_hip,      24: right_hip
        l_shoulder = landmarks.get(11)
        r_shoulder = landmarks.get(12)
        l_hip      = landmarks.get(23)
        r_hip      = landmarks.get(24)

        # ── Missing key landmarks ─────────────────────────────────────────────
        if any(lm is None for lm in [l_shoulder, r_shoulder, l_hip, r_hip]):
            self._reset_state(state)
            return "Normal Activity"

        # ── Visibility check — all 4 key points must be clearly visible ───────
        visibilities = [l_shoulder[3], r_shoulder[3], l_hip[3], r_hip[3]]
        if min(visibilities) < VISIBILITY_MIN:
            # Weak detection — do NOT infer fall from partial landmarks
            self._reset_state(state)
            return "Normal Activity"

        # ── Compute body angle ────────────────────────────────────────────────
        shoulder_mid = [(l_shoulder[0] + r_shoulder[0]) / 2,
                        (l_shoulder[1] + r_shoulder[1]) / 2]
        hip_mid      = [(l_hip[0] + r_hip[0]) / 2,
                        (l_hip[1] + r_hip[1]) / 2]

        angle = calculate_angle(shoulder_mid, hip_mid)

        # ── Compute hip drop velocity ─────────────────────────────────────────
        current_hip_y  = hip_mid[1]
        drop_velocity  = 0.0
        if state.last_hip_y is not None:
            drop_velocity = current_hip_y - state.last_hip_y
        state.last_hip_y = current_hip_y

        # ── Fall decision logic ───────────────────────────────────────────────
        # A person is considered horizontal only if the body angle is clearly past threshold
        is_horizontal = angle > FALL_ANGLE_THRESHOLD

        if is_horizontal:
            state.horizontal_frame_count += 1
            if state.horizontal_start_time is None:
                state.horizontal_start_time = time.time()

            elapsed = time.time() - state.horizontal_start_time

            # BOTH conditions must be true:
            #   1. Has been horizontal for FALL_TIME_THRESHOLD seconds
            #   2. Was in horizontal posture for MIN_HORIZONTAL_FRAMES consecutive frames
            # Drop velocity is an optional BOOSTER (cuts time in half) not a standalone trigger
            time_threshold = FALL_TIME_THRESHOLD
            if drop_velocity > FALL_DROP_THRESHOLD:
                time_threshold = FALL_TIME_THRESHOLD / 2  # Speed up confirmation if fast drop

            if elapsed >= time_threshold and state.horizontal_frame_count >= MIN_HORIZONTAL_FRAMES:
                state.is_falling = True
                return "Fall Detected"
        else:
            # Person is upright — reset fall state
            self._reset_state(state)

        return "Normal Activity"

    def _reset_state(self, state):
        state.horizontal_start_time  = None
        state.horizontal_frame_count = 0
        state.is_falling             = False

    def cleanup_old_states(self, current_person_ids):
        """Remove states for persons no longer in frame."""
        for k in [k for k in self.person_states if k not in current_person_ids]:
            del self.person_states[k]
