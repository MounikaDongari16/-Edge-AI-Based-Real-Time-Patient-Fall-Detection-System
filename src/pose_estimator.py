import cv2
import mediapipe as mp
import numpy as np
from config import POSE_CONNECTIONS_COLOR, POSE_LANDMARK_COLOR

class PoseEstimator:
    def __init__(self, static_image_mode=True, model_complexity=1, smooth_landmarks=True,
                 min_detection_confidence=0.5, min_tracking_confidence=0.5):

        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=static_image_mode,
            model_complexity=model_complexity,
            smooth_landmarks=smooth_landmarks,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.drawing_spec_landmarks = self.mp_draw.DrawingSpec(color=POSE_LANDMARK_COLOR, thickness=2, circle_radius=2)
        self.drawing_spec_connections = self.mp_draw.DrawingSpec(color=POSE_CONNECTIONS_COLOR, thickness=2, circle_radius=2)

    def process_frame(self, frame):
        """
        Processes a frame and returns landmarks.
        """
        # Convert to RGB
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(img_rgb)
        return results

    def draw_pose(self, frame, results):
        """
        Draws the pose landmarks and connections on the frame.
        """
        if results.pose_landmarks:
            self.mp_draw.draw_landmarks(
                frame,
                results.pose_landmarks,
                self.mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=self.drawing_spec_landmarks,
                connection_drawing_spec=self.drawing_spec_connections
            )
        return frame

    def get_landmarks_dict(self, results, crop_box=None, global_shape=None):
        """
        Returns a dictionary of landmarks.
        If crop_box and global_shape are provided, translates landmarks to global coordinates.
        crop_box: [x1, y1, x2, y2]
        global_shape: (height, width)
        """
        if not results.pose_landmarks:
            return None
        
        landmarks = {}
        for id, lm in enumerate(results.pose_landmarks.landmark):
            # Normal MediaPipe landmarks are 0.0 to 1.0 relative to input image
            lx, ly = lm.x, lm.y
            
            if crop_box is not None and global_shape is not None:
                # Map crop coordinates back to global
                cx1, cy1, cx2, cy2 = crop_box
                crop_w = cx2 - cx1
                crop_h = cy2 - cy1
                
                # Point in crop pixels
                px = lx * crop_w
                py = ly * crop_h
                
                # Global pixels
                gx = cx1 + px
                gy = cy1 + py
                
                # Global normalized
                lx = gx / global_shape[1]
                ly = gy / global_shape[0]

            landmarks[id] = [lx, ly, lm.z, lm.visibility]
        return landmarks

    def draw_landmarks_global(self, frame, landmarks_dict):
        """
        Draws landmarks on the global frame using a landmarks dictionary.

        landmarks_dict: {id: [x, y, z, visibility]}
        """
        if landmarks_dict is None:
            return frame
            
        h, w, _ = frame.shape
        
        # Draw connections
        for connection in self.mp_pose.POSE_CONNECTIONS:
            start_id, end_id = connection
            if start_id in landmarks_dict and end_id in landmarks_dict:
                start_lm = landmarks_dict[start_id]
                end_lm = landmarks_dict[end_id]
                
                if start_lm[3] > 0.5 and end_lm[3] > 0.5:
                    pt1 = (int(start_lm[0] * w), int(start_lm[1] * h))
                    pt2 = (int(end_lm[0] * w), int(end_lm[1] * h))
                    cv2.line(frame, pt1, pt2, POSE_CONNECTIONS_COLOR, 2)
                    
        # Draw points
        for id, lm in landmarks_dict.items():
            if lm[3] > 0.5:
                pt = (int(lm[0] * w), int(lm[1] * h))
                cv2.circle(frame, pt, 2, POSE_LANDMARK_COLOR, -1)
                
        return frame

