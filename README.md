so i want to push 

This system uses MediaPipe Pose and OpenCV to detect patient falls in real-time using a standard webcam. All processing is done locally to ensure privacy compliance.

## Features
- **Multi-Person Detection**: Uses **RT-DETR** to identify and track multiple persons in the frame.
- **Crop-and-Process Pipeline**: Runs **MediaPipe Pose** only on detected person regions for better performance and multi-target support.
- **Independent Fall Detection**: Analyzes body angle, sudden vertical movements, and horizontal posture duration for each person separately.
- **Privacy First**: All processing is local. No video or images are stored or transmitted.
- **Alert Logging**: Logs events to `logs/fall_events.csv` with `person_id`.
- **Status Overlay**: Real-time bounding boxes and status text per person.

## Architecture
- `app.py`: Main entry point orchestrating the Detection -> Crop -> Pose -> Fall pipeline.
- `config.py`: Configuration for RT-DETR, MediaPipe, and fall thresholds.
- `src/detector.py`: Person detection using RT-DETR.
- `src/pose_estimator.py`: Pose landmark detection and global visualization.
- `src/fall_detector.py`: Multi-person state tracking and fall logic.
- `src/alert_system.py`: CSV logging with person IDs and optional cloud metadata.
- `src/utils.py`: Geometric utility functions.


## Setup & Installation
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the application:
   ```bash
   python app.py
   ```

## Detection Logic
The system triggers a "Fall Detected" status if:
1. The Angle between the shoulder-hip line and the vertical axis exceeds **60 degrees**.
2. This horizontal state persists for at least **2 seconds**.
3. **OR** A sudden downward movement (drop) of the hip is detected while horizontal.

## Privacy Compliance
- **Local Inference**: All AI models run on your machine.
- **Data Minimization**: Only alert metadata (timestamp, room ID) is saved.
- **No Storage**: No video or images are recorded.
