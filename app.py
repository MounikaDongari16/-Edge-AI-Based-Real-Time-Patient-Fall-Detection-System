import cv2
import time
import threading
import os
import numpy as np
from src.camera import Camera
from src.pose_estimator import PoseEstimator
from src.fall_detector import FallDetector
from src.alert_system import AlertSystem
from src.detector import PersonDetector
from config import TEXT_COLOR_NORMAL, TEXT_COLOR_FALL, TEXT_COLOR_NONE

FRAME_OUTPUT_PATH  = "logs/latest_frame.jpg"
FRAME_SAVE_INTERVAL = 0.1   # ~10 fps to dashboard

# ── Shared state for background RT-DETR thread ────────────────────────────────
_detector_lock   = threading.Lock()
_latest_boxes    = []          # list of [x1,y1,x2,y2] from last RT-DETR run
_detector_frame  = None        # frame waiting to be processed
_detector_ready  = threading.Event()

def _detector_worker(detector):
    """Background thread: runs RT-DETR whenever a new frame is available."""
    global _latest_boxes, _detector_frame
    while True:
        _detector_ready.wait()          # block until main loop signals
        _detector_ready.clear()
        with _detector_lock:
            frame = _detector_frame
        if frame is None:
            continue
        try:
            boxes = detector.detect_persons(frame)
        except Exception:
            boxes = []
        with _detector_lock:
            _latest_boxes = boxes

def _draw_boxes(frame, boxes):
    """Draw RT-DETR bounding boxes and person IDs."""
    for i, (x1, y1, x2, y2) in enumerate(boxes):
        label = f"Person_{i+1}"
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 200, 255), 2)
        cv2.rectangle(frame, (x1, y1 - 22), (x1 + len(label)*11, y1), (0, 200, 255), -1)
        cv2.putText(frame, label, (x1 + 4, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

def main():
    global _detector_frame

    camera         = Camera()
    pose_estimator = PoseEstimator(static_image_mode=False,
                                   min_detection_confidence=0.6,
                                   min_tracking_confidence=0.6)
    fall_detector  = FallDetector()
    alert_system   = AlertSystem()

    # Start RT-DETR in background thread
    detector = PersonDetector()
    t = threading.Thread(target=_detector_worker, args=(detector,), daemon=True)
    t.start()
    print("Hybrid Fall Detection System started (MediaPipe + RT-DETR).")
    print("Press 'q' to exit.")

    os.makedirs("logs", exist_ok=True)
    last_frame_save  = 0
    detector_interval = 0.5     # send frame to RT-DETR every 0.5s
    last_detect_time  = 0

    # Normal resizable window (960×540)
    win_name = "Fall Detection | MediaPipe + RT-DETR"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, 960, 540)

    while camera.is_opened():
        frame = camera.get_frame()
        if frame is None:
            break

        h, w, _ = frame.shape
        display_frame = frame.copy()

        # ── MediaPipe Pose (every frame) ──────────────────────────────────────
        pose_results = pose_estimator.process_frame(frame)
        landmarks    = pose_estimator.get_landmarks_dict(pose_results)

        # ── Fall Detection ────────────────────────────────────────────────────
        status = fall_detector.check_fall("Primary_Person", landmarks)
        alert_system.log_event("Primary_Person", status)
        # (person count is updated below using RT-DETR boxes)


        # ── Send frame to RT-DETR background thread every 0.5s ───────────────
        now = time.time()
        if now - last_detect_time >= detector_interval:
            with _detector_lock:
                _detector_frame = frame.copy()
            _detector_ready.set()
            last_detect_time = now

        # ── Draw RT-DETR boxes (read last result) ─────────────────────────────
        with _detector_lock:
            boxes = list(_latest_boxes)
        _draw_boxes(display_frame, boxes)

        # Use RT-DETR box count for live stats (fallback to MediaPipe if no boxes yet)
        if boxes:
            person_ids = [f"Person_{i+1}" for i in range(len(boxes))]
        else:
            person_ids = ["Primary_Person"] if landmarks else []
        alert_system.reset_active_persons(person_ids)

        # ── Draw MediaPipe skeleton ───────────────────────────────────────────
        if landmarks:
            pose_estimator.draw_landmarks_global(display_frame, landmarks)

        # ── Person count label (top right) ────────────────────────────────────
        count_text = f"Persons: {len(boxes)}"
        cv2.putText(display_frame, count_text, (w - 180, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2)

        # ── Status banner ─────────────────────────────────────────────────────
        if status == "Fall Detected":
            color = TEXT_COLOR_FALL
        elif status == "Normal Activity":
            color = TEXT_COLOR_NORMAL
        else:
            color = TEXT_COLOR_NONE
        cv2.rectangle(display_frame, (0, 0), (w - 200, 50), (0, 0, 0), -1)
        cv2.putText(display_frame, f"Status: {status}",
                    (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)

        # ── Save frame for Streamlit dashboard ────────────────────────────────
        if now - last_frame_save >= FRAME_SAVE_INTERVAL:
            cv2.imwrite(FRAME_OUTPUT_PATH, display_frame)
            last_frame_save = now

        cv2.imshow(win_name, display_frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    camera.release()
    cv2.destroyAllWindows()
    print("System stopped.")

if __name__ == "__main__":
    main()
