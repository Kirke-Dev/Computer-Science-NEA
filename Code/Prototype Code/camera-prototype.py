import cv2
import mediapipe as mp
import math
import numpy as np

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
LANDMARKS = [[11, 13, 15], [12, 14, 16]]
pose = mp_pose.Pose(
    static_image_mode=False,
    model_complexity=1,
    smooth_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5,
)


def calculate_angles(a, b, c):
    """Calculate the angle between 3 landmarks (vertex b)"""
    # store vectors in numpy array
    ba = np.array([a.x - b.x, a.y - b.y, a.z - b.z])
    bc = np.array([c.x - b.x, c.y - b.y, c.z - b.z])

    # Calculate angle between vectors
    dot_product = np.dot(ba, bc)
    mag_ba = np.linalg.norm(ba)
    mag_bc = np.linalg.norm(bc)

    # Guard against division by zero
    if mag_ba == 0 or mag_bc == 0:
        return 0.0

    # Clamp to avoid floating-point errors pushing outside arccos domain
    cos_angle = max(-1.0, min(1.0, dot_product / (mag_ba * mag_bc)))

    return math.degrees(math.acos(cos_angle))


def get_landmark_angles(pose_landmarks, landmarks):
    """Returns the angle between 3 landmarks, specified in a list"""
    # check that each landmark is actually visible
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
    """draws the pose landmarks onto the displayed frame"""
    # creates a copy of the displayed frame to edit
    annotated_frame = frame.copy()
    if results.pose_landmarks:
        # draws out the landmarks on the frame copy
        mp_drawing.draw_landmarks(
            annotated_frame,
            results.pose_landmarks,
            mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style(),
        )
    # display the annotated frame
    cv2.imshow("Pose Detection", annotated_frame)


cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Could not open webcam.")
    exit()

# Optional: set resolution for better performance
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 680)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 460)

print("Press 'q' to quit.")


while True:
    ret, frame = cap.read()
    if not ret:
        break
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = get_results(rgb_frame, pose)
    draw_pose(results)
    # print left arm angle
    print(
        f"Left Arm Angle: {get_landmark_angles(results.pose_landmarks, LANDMARKS[0])}"
    )
    # print right arm angle
    print(
        f"Right Arm Angle: {get_landmark_angles(results.pose_landmarks, LANDMARKS[1])}"
    )
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
pose.close()
