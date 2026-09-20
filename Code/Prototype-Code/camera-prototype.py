import csv
import time

import cv2
import mediapipe as mp
import numpy as np
import math

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

# Landmark triplets for the left and right shoulder-elbow-wrist angles.
LANDMARKS = [[11, 13, 15], [12, 14, 16]]

# Number-key labels for the structured pose test list. Press the matching
# key immediately before performing each pose so the CSV log can be split
# and analysed by pose afterwards (dropout rate, angle standard deviation).
POSE_LABELS = {
    ord("1"): "side_sagittal_swing",
    ord("2"): "side_frontal_swing",
    ord("3"): "side_diagonal_swing",
    ord("4"): "side_crossbody_horizontal",
    ord("5"): "side_full_extension_hold",
    ord("6"): "side_dynamic_rep",
    ord("7"): "front_sagittal_swing",
    ord("8"): "front_frontal_swing",
    ord("9"): "front_full_extension_hold",
}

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
    return None


def get_visibility(pose_landmarks, index):
    """Return a single landmark's visibility score, or None if nothing was detected.

    Logged separately from the computed angle so a dropped angle (None)
    can be traced back to which specific landmark fell below the 0.5
    visibility threshold, rather than just knowing that it happened.
    """
    if pose_landmarks:
        return pose_landmarks.landmark[index].visibility
    return None


def get_results(rgb_frame, model):
    """Returns the results made from the selected model"""
    return model.process(rgb_frame)


def draw_pose(frame, results, pose_label):
    """Draw pose landmarks and the current pose label on a mirrored copy of the frame."""
    annotated_frame = cv2.flip(frame.copy(), 1)
    if results.pose_landmarks:
        mp_drawing.draw_landmarks(
            annotated_frame,
            results.pose_landmarks,
            mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style(),
        )
    # Burn the active pose label into the frame so it stays aligned with the
    # video during later review, without needing to cross-reference timestamps
    # against a separate log or terminal scrollback.
    cv2.putText(
        annotated_frame,
        pose_label,
        (10, 25),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 0),
        2,
    )
    cv2.imshow("Pose Detection", annotated_frame)


def open_angle_log(path="angle_log.csv"):
    """Open the CSV log and write its header row. Returns (file, writer)."""
    csv_file = open(path, "w", newline="")
    csv_writer = csv.writer(csv_file)
    csv_writer.writerow(
        [
            "timestamp",
            "pose_label",
            "left_arm_angle",
            "right_arm_angle",
            "left_shoulder_vis",
            "left_elbow_vis",
            "left_wrist_vis",
            "right_shoulder_vis",
            "right_elbow_vis",
            "right_wrist_vis",
        ]
    )
    return csv_file, csv_writer


def log_frame(
    csv_writer, timestamp, pose_label, pose_landmarks, left_angle, right_angle
):
    """Write one row of angle + visibility data for the current frame.

    Logged at full camera frame rate (not throttled) so jitter during a
    held pose can be measured afterwards as a standard deviation, and
    dropout rate can be measured as the proportion of None angles per
    pose_label, rather than being estimated from a handful of samples.
    """
    csv_writer.writerow(
        [
            timestamp,
            pose_label,
            left_angle,
            right_angle,
            get_visibility(pose_landmarks, 11),
            get_visibility(pose_landmarks, 13),
            get_visibility(pose_landmarks, 15),
            get_visibility(pose_landmarks, 12),
            get_visibility(pose_landmarks, 14),
            get_visibility(pose_landmarks, 16),
        ]
    )


def main():
    # Use the DirectShow backend on Windows and stop if no camera is available.
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        exit()

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    csv_file, csv_writer = open_angle_log()

    print("Press 'q' to quit.")
    print("Press 1-9 to tag the pose currently being performed:")
    for key, label in POSE_LABELS.items():
        print(f"  {chr(key)}: {label}")

    current_pose_label = "unlabeled"
    last_print_time = 0

    while True:
        now = time.time()
        ret, frame = cap.read()
        if not ret:
            break

        # MediaPipe expects RGB; mirroring is applied before pose detection and display.
        rgb_frame = cv2.flip(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), 1)
        results = get_results(rgb_frame, pose)
        draw_pose(frame, results, current_pose_label)

        left_angle = get_landmark_angles(results.pose_landmarks, LANDMARKS[0])
        right_angle = get_landmark_angles(results.pose_landmarks, LANDMARKS[1])

        # Logged every frame (~30fps), independent of the throttled console
        # output below, so post-session analysis has full-rate data.
        log_frame(
            csv_writer,
            now,
            current_pose_label,
            results.pose_landmarks,
            left_angle,
            right_angle,
        )

        # Limit console output so angles are reported at most once every second.
        if now - last_print_time >= 1.0:
            print(f"Left Arm Angle: {left_angle}")
            print(f"Right Arm Angle: {right_angle}")
            last_print_time = now

        key = cv2.waitKey(1) & 0xFF
        if key in POSE_LABELS:
            current_pose_label = POSE_LABELS[key]
            print(f"Pose label set to: {current_pose_label}")
        if key == ord("q"):
            break

    csv_file.close()
    cap.release()
    cv2.destroyAllWindows()
    pose.close()


if __name__ == "__main__":
    main()
