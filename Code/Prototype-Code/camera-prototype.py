import cv2
import mediapipe as mp
import numpy as np
import time
import math
import numpy as np
import time

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
# Landmark triplets for the left and right shoulder-elbow-wrist angles.
LANDMARKS = [[11, 13, 15], [12, 14, 16]]

# Configure MediaPipe to track a live camera stream.
pose = mp_pose.Pose(
    static_image_mode=False,
    model_complexity=1,
    smooth_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5,
)


def calculate_angles(a, b, c):
    """Calculate the angle between 3 landmarks, with b as the vertex."""
    ba = np.array([a.x - b.x, a.y - b.y, a.z - b.z])
    bc = np.array([c.x - b.x, c.y - b.y, c.z - b.z])

    dot_product = np.dot(ba, bc)
    mag_ba = np.linalg.norm(ba)
    mag_bc = np.linalg.norm(bc)

    # Coincident landmarks cannot define an angle.
    if mag_ba == 0 or mag_bc == 0:
        return 0.0

    # Clamp rounding errors before converting the result from radians to degrees.
    cos_angle = max(-1.0, min(1.0, dot_product / (mag_ba * mag_bc)))

    return math.degrees(math.acos(cos_angle))


def get_landmark_angles(pose_landmarks, landmarks):
    """Return an angle only when all three landmarks are sufficiently visible."""
    if (
        pose_landmarks
        and np.array(
            [
                pose_landmarks.landmark[landmark].visibility > 0.5
                for landmark in landmarks
            ]
        ).all()
    ):
        return calculate_angles(
            pose_landmarks.landmark[landmarks[0]],
            pose_landmarks.landmark[landmarks[1]],
            pose_landmarks.landmark[landmarks[2]],
        )


def get_results(rgb_frame, model):
    """Returns the results made from the selected model"""
    return model.process(rgb_frame)


def draw_pose(results):
    """Draw pose landmarks on a mirrored copy of the current frame."""
    annotated_frame = cv2.flip(frame.copy(), 1)
    if results.pose_landmarks:
        mp_drawing.draw_landmarks(
            annotated_frame,
            results.pose_landmarks,
            mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style(),
        )
    cv2.imshow("Pose Detection", annotated_frame)


# Use the DirectShow backend on Windows and stop if no camera is available.
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    print("Error: Could not open webcam.")
    exit()

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

print("Press 'q' to quit.")

last_time = 0
while True:
    now = time.time()
    ret, frame = cap.read()
    if not ret:
        break
    # MediaPipe expects RGB; mirroring is applied before pose detection and display.
    rgb_frame = cv2.flip(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), 1)
    results = get_results(rgb_frame, pose)
    draw_pose(results)
    # Limit console output so angles are reported at most once every second.
    if now - last_time >= 1.0:
        print(
            f"Left Arm Angle: {get_landmark_angles(results.pose_landmarks, LANDMARKS[0])}"
        )
        print(
            f"Right Arm Angle: {get_landmark_angles(results.pose_landmarks, LANDMARKS[1])}"
        )
        last_time = now - 0
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
pose.close()