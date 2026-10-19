import cv2
import mediapipe as mp
import numpy as np
from joint_analysis.analyser import Analyser
from exercises.exercise_loader import *


'''THIS FILE IS A TEMPORARY TESTING GROUND TO MAKE SURE ALL OTHER MODULES ARE WORKING, THEN IT WILL BE TRANSFERRED TO AN EVENT BUS ARCHITECTURE'''
# constants for the resolution of webcam
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# constant for file path to exercises
EXERCISE_PATH = 'exercises/templates/'
# reference mediapipe solution components
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

def initialise_exercise(model):
    '''Function to initalise the exercise and corresponding analyser'''
    filename = EXERCISE_PATH + input('Enter Exercise File Name:') + '.json'
    current_exercise = load_exercise(filename)
    current_analyser = Analyser(model, current_exercise)
    return current_exercise, current_analyser

def draw_pose(frame, results):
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


def main():
    # initialise the model once, at execution time — no import side effects
    model = mp_pose.Pose(
        static_image_mode=False,
        model_complexity=1,
        smooth_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    exercise, analyser = initialise_exercise(model)

    # Use the DirectShow backend on Windows and stop if no camera is available.
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        exit()

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    print("Press 'q' to quit.")
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        # MediaPipe expects RGB; mirroring is applied before pose detection and display.
        rgb_frame = cv2.flip(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), 1)
        analyser.update_results(rgb_frame)
        draw_pose(frame, analyser.get_results())
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    model.close()



main()


    