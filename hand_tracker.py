from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from dataclasses import dataclass
import cv2, time
import mediapipe as mp



@dataclass
class Hand:
    label: str                      # "Left" or "Right"
    score: float                    # how sure MediaPipe is about the label, 0 to 1
    points: list[tuple[int, int]]   # 21 (x, y) pixel positions

class HandTracker:
    def __init__(self, model_path, num_hands=2):
        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=model_path),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=num_hands,
        )
        self.landmarker = vision.HandLandmarker.create_from_options(options)

    def detect(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)    
        timestamp_ms = int(time.monotonic() * 1000)
        detection_result = self.landmarker.detect_for_video(mp_image, timestamp_ms)
        h, w = frame.shape[:2]
        hands = []
        for landmarks, handedness in zip(detection_result.hand_landmarks, detection_result.handedness):
            points = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]
            category = handedness[0]
            hands.append(Hand(label=category.category_name, score=category.score, points=points))
        return hands

    def draw(self, frame, hands):
        for hand in hands:
            for conn in vision.HandLandmarksConnections.HAND_CONNECTIONS:
                cv2.line(frame, hand.points[conn.start], hand.points[conn.end], (255, 255, 255), 2)
            for point in hand.points:
                cv2.circle(frame, point, 5, (0, 255, 0), -1)
            cv2.putText(frame, f"{hand.label} ({hand.score:.2f})", hand.points[0],
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
            for i, point in enumerate(hand.points):
                radius = 9 if i in (4, 8) else 5
                color = (0, 0, 255) if i in (4, 8) else (0, 255, 0)
                cv2.circle(frame, point, radius, color, -1)

    def close(self):
        self.landmarker.close()