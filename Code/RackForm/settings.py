"""Shared system-wide defaults for RackForm.

Exercise-specific thresholds, endpoint targets, state transitions and alert
patterns belong in their respective JSON definitions rather than here.
"""

# Measurement timing. Threshold dropout handling and scoring coverage must use
# exactly the same limit, so this is deliberately defined only once.
MAX_SAMPLE_GAP_SECONDS = 0.25

# Form-scoring quality requirements.
MINIMUM_SCORED_CRITERION_COVERAGE = 0.50
MINIMUM_CRITERION_COVERAGE = 0.50
MINIMUM_CRITERION_SAMPLES = 3

# Pose landmark and angle-filter defaults.
MIN_LANDMARK_VISIBILITY = 0.75
ONE_EURO_BETA = 0.02
ONE_EURO_MIN_CUTOFF_HZ = 1.0
ONE_EURO_D_CUTOFF_HZ = 1.0

# Live camera and MediaPipe defaults.
DEFAULT_CAMERA_INDEX = 0
CAMERA_FRAME_WIDTH = 640
CAMERA_FRAME_HEIGHT = 480
TARGET_DISPLAY_FPS = 15
POSE_MODEL_COMPLEXITY = 2
POSE_MIN_DETECTION_CONFIDENCE = 0.60
POSE_MIN_TRACKING_CONFIDENCE = 0.70
