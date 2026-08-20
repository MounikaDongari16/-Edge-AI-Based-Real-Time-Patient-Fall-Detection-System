import cv2
import time
from config import WEBCAM_INDEX, FRAME_WIDTH, FRAME_HEIGHT

class Camera:
    def __init__(self, index=WEBCAM_INDEX):
        self.cap = cv2.VideoCapture(index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        
    def get_frame(self):
        ret, frame = self.cap.cap.read() if hasattr(self.cap, 'cap') else self.cap.read()
        if not ret:
            return None
        return frame
    
    def release(self):
        self.cap.release()

    def is_opened(self):
        return self.cap.isOpened()
