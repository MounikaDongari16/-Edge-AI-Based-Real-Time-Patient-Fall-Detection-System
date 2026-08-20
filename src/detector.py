from ultralytics import RTDETR
import cv2
from config import DETECTOR_MODEL_PATH, DETECTOR_CONFIDENCE, PERSON_CLASS_ID

class PersonDetector:
    def __init__(self, model_path=DETECTOR_MODEL_PATH):
        # rtdetr-r18vd.pt will be auto-downloaded if not present
        self.model = RTDETR(model_path)
        
    def detect_persons(self, frame):
        """
        Detects persons in a frame.
        Returns: list of bounding boxes [x1, y1, x2, y2]
        """
        results = self.model.predict(frame, conf=DETECTOR_CONFIDENCE, classes=[PERSON_CLASS_ID], verbose=False)
        boxes = []
        if len(results) > 0:
            for box in results[0].boxes:
                # Get coordinates
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                boxes.append([int(x1), int(y1), int(x2), int(y2)])
        return boxes
