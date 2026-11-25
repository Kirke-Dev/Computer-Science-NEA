
"""RackForm live exercise analysis and component integration demo.

Run from the RackForm directory:
    python src/main.py --demo
    python src/main.py --demo --demo-delay 0
    python src/main.py
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXERCISE_DIR = PROJECT_ROOT / "exercises" / "templates"
ALERTS_FILE = PROJECT_ROOT / "warning_systems" / "alerts.json"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from settings import (
    CAMERA_FRAME_HEIGHT,
    CAMERA_FRAME_WIDTH,
    DEFAULT_CAMERA_INDEX,
    MIN_LANDMARK_VISIBILITY,
    ONE_EURO_BETA,
    ONE_EURO_MIN_CUTOFF_HZ,
    POSE_MIN_DETECTION_CONFIDENCE,
    POSE_MIN_TRACKING_CONFIDENCE,
    POSE_MODEL_COMPLEXITY,
    TARGET_DISPLAY_FPS,
)
from feedback.set_summary import build_set_summary
from feedback.set_accumulator import SetFeedbackAccumulator 

FRAME_WIDTH = CAMERA_FRAME_WIDTH
FRAME_HEIGHT = CAMERA_FRAME_HEIGHT


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="RackForm live exercise form analysis"
    )
    parser.add_argument(
        "--exercise",
        default="test",
        help="Exercise template name or JSON file path"
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=DEFAULT_CAMERA_INDEX,
        help="Camera index in live mode"
    )
    parser.add_argument(
        "--target-reps",
        type=int,
        default=None,
        help="End the live set automatically after this many completed reps"
    )
    parser.add_argument(
        "--weight",
        type=float,
        default=None,
        help="Weight used for the set, in kilograms"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run scripted tests without a webcam"
    )
    parser.add_argument(
        "--demo-delay",
        type=float,
        default=0.6,
        help="Delay between simulated phases in seconds"
    )
    parser.add_argument(
        "--model-complexity",
        type=int,
        choices=(0, 1, 2),
        default=POSE_MODEL_COMPLEXITY,
        help=(
            "MediaPipe pose model complexity "
            f"(default: {POSE_MODEL_COMPLEXITY})"
        )
    )
    parser.add_argument(
        "--filter-beta",
        type=float,
        default=ONE_EURO_BETA,
        help=(
            "One Euro filter responsiveness "
            f"(default: {ONE_EURO_BETA})"
        )
    )
    parser.add_argument(
        "--filter-min-cutoff",
        type=float,
        default=ONE_EURO_MIN_CUTOFF_HZ,
        help=(
            "One Euro filter minimum cutoff frequency "
            f"(default: {ONE_EURO_MIN_CUTOFF_HZ})"
        )
    )
    parser.add_argument(
        "--mediapipe-smoothing",
        action="store_true",
        help="Enable MediaPipe landmark smoothing as well as angle filtering"
    )
    return parser.parse_args()


def find_exercise_file(argument):
    """Resolve an exercise name or path to an existing JSON file."""
    path = Path(argument).expanduser()

    if path.is_file():
        return path.resolve()

    filename = path.name

    if not filename.lower().endswith(".json"):
        filename += ".json"

    path = EXERCISE_DIR / filename

    if not path.is_file():
        raise FileNotFoundError(
            f"Cannot find exercise template: {path}"
        )

    return path


def load_components(exercise_argument):
    """Load the exercise and warning-system configuration."""
    from exercises.exercise_loader import load_exercise
    from warning_systems.warning_system import WarningSystem

    exercise_file = find_exercise_file(exercise_argument)

    with exercise_file.open(encoding="utf-8") as file:
        exercise_data = json.load(file)

    exercise = load_exercise(str(exercise_file))

    with ALERTS_FILE.open(encoding="utf-8") as file:
        alert_data = json.load(file)

    warning_system = WarningSystem(
        alert_data["alert_values"],
        alert_data["alert_patterns"]
    )

    print(
        f"Loaded exercise: {exercise.name} ({exercise.id})"
    )
    print(
        f"Loaded {len(exercise.angles)} angles, "
        f"{len(exercise.thresholds)} thresholds and "
        f"{len(exercise.endpoints)} endpoints"
    )
    print(
        f"Loaded {len(warning_system.alert_values)} warning severities"
    )

    return exercise, exercise_data, warning_system


class FakePoseModel:
    """Provide simulated MediaPipe-like landmarks for analyser tests."""

    def __init__(self, pose_detected=True, visibility=1.0):
        self.pose_detected = pose_detected
        self.visibility = visibility

    def process(self, _frame):
        if not self.pose_detected:
            return SimpleNamespace(
                pose_landmarks=None,
                pose_world_landmarks=None
            )

        image_landmarks = [
            SimpleNamespace(
                x=0.02 * index,
                y=0.015 * ((index * index) % 11),
                z=0.01 * ((index * 3) % 7),
                visibility=self.visibility
            )
            for index in range(33)
        ]

        world_landmarks = [
            SimpleNamespace(
                x=0.01 * index,
                y=0.02 * ((index * index) % 13),
                z=0.015 * ((index * 7) % 11),
                visibility=self.visibility
            )
            for index in range(33)
        ]

        return SimpleNamespace(
            pose_landmarks=SimpleNamespace(
                landmark=image_landmarks
            ),
            pose_world_landmarks=SimpleNamespace(
                landmark=world_landmarks
            )
        )


def test_analyser(exercise):
    """Test angle calculation, filtering and missing-pose handling."""
    from joint_analysis.analyser import Analyser

    analyser = Analyser(
        FakePoseModel(),
        exercise.angles
    )
    analyser.update_results(None)
    angle_values = analyser.get_angle_values()

    expected_names = {
        angle.name for angle in exercise.angles
    }

    if set(angle_values) != expected_names:
        raise AssertionError(
            "Analyser returned unexpected angle names"
        )

    if any(value is None for value in angle_values.values()):
        raise AssertionError(
            "Analyser failed to calculate an angle"
        )

    no_pose_model = FakePoseModel(pose_detected=False)
    no_pose_analyser = Analyser(
        no_pose_model,
        exercise.angles
    )
    no_pose_analyser.update_results(None)
    missing_values = no_pose_analyser.get_angle_values()

    if any(value is not None for value in missing_values.values()):
        raise AssertionError(
            "Analyser should return None when no pose is detected"
        )

    low_confidence_analyser = Analyser(
        FakePoseModel(
            visibility=MIN_LANDMARK_VISIBILITY - 0.01
        ),
        exercise.angles
    )
    low_confidence_analyser.update_results(None)
    low_confidence_values = (
        low_confidence_analyser.get_angle_values()
    )

    if any(
        value is not None
        for value in low_confidence_values.values()
    ):
        raise AssertionError(
            "Analyser should reject landmarks below the configured "
            "visibility threshold"
        )

    print(
        "[PASS] Analyser: world landmarks, visibility confidence, "
        "filtering and missing-pose handling"
    )


def test_world_angle_calculation():
    """Test 3D angle calculation directly from world coordinates."""
    import math

    from joint_analysis.analysis_math import calculate_angle

    point_a = SimpleNamespace(
        x=0.1,
        y=0.0,
        z=0.0
    )
    vertex = SimpleNamespace(
        x=0.0,
        y=0.0,
        z=0.0
    )
    point_c = SimpleNamespace(
        x=0.0,
        y=0.0,
        z=0.1
    )

    angle = calculate_angle(
        point_a,
        vertex,
        point_c
    )

    if not math.isclose(angle, 90.0, abs_tol=0.01):
        raise AssertionError(
            f"World-coordinate 3D angle was incorrect: {angle}"
        )

    coincident_angle = calculate_angle(
        vertex,
        vertex,
        point_c
    )

    if coincident_angle is not None:
        raise AssertionError(
            "Coincident landmarks should not produce an angle"
        )

    print(
        "[PASS] Angle calculation: unscaled 3D world coordinates"
    )


def get_guard_groups(state_name, state_config):
    """Return the guard groups required by the state configuration."""
    try:
        return state_config["guard_groups"]
    except KeyError as error:
        raise KeyError(
            f"State '{state_name}' must define 'guard_groups'"
        ) from error


def set_guard_value(values, guard):
    """Set an angle to a value that satisfies one guard."""
    angle_name, operator, raw_limit = guard.split()
    limit = float(raw_limit)

    if operator == "<":
        values[angle_name] = limit - 10

    elif operator == ">":
        values[angle_name] = limit + 10

    else:
        raise ValueError(
            f"Unsupported guard operator: {operator}"
        )


def make_angles(exercise, exercise_data, target_state):
    """Create angle values that satisfy one complete guard group."""
    values = {
        angle.name: float(angle.get_start_value())
        for angle in exercise.angles
    }

    for threshold in exercise_data.get("thresholds", {}).values():
        angle_name = threshold["angle_name"]
        limit = float(threshold["value"])

        if threshold["type"] == "min":
            values[angle_name] = limit - 5

        elif threshold["type"] == "max":
            values[angle_name] = limit + 5

        else:
            raise ValueError(
                f"Unknown threshold type: {threshold['type']}"
            )

    state_config = exercise_data["state_machine"]["states"][
        target_state
    ]
    guard_groups = get_guard_groups(
        target_state,
        state_config
    )

    if not guard_groups:
        raise ValueError(
            f"State '{target_state}' has no guard groups"
        )

    # One fully satisfied group is enough to trigger the transition.
    for guard in guard_groups[0]:
        set_guard_value(values, guard)

    return values


def test_guard_group_logic(exercise_data):
    """Test AND conditions, OR alternatives and missing-angle handling."""
    from exercises.state_machine import RepStateMachine

    transition_groups = [
        [
            "left_knee < 100",
            "left_hip < 110"
        ],
        [
            "right_knee < 100",
            "right_hip < 110"
        ]
    ]
    states = {
        "idle": {"guard_groups": transition_groups},
        "concentric": {"guard_groups": transition_groups},
        "lockout": {"guard_groups": transition_groups},
        "eccentric": {"guard_groups": transition_groups},
    }

    machine = RepStateMachine(
        "concentric",
        1.5,
        states
    )

    angles = {
        "left_knee": 80,
        "left_hip": None,
        "right_knee": None,
        "right_hip": None
    }

    # A partial guard group must not trigger a transition.
    machine.update(
        angles,
        timestamp=0.0
    )

    if machine.current_state != "idle":
        raise AssertionError(
            "A partial guard group should not trigger a transition"
        )

    # A complete alternative group should trigger the transition.
    angles["right_knee"] = 90
    angles["right_hip"] = 100

    machine.update(
        angles,
        timestamp=0.1
    )

    if machine.current_state != "concentric":
        raise AssertionError(
            "A complete alternative guard group did not trigger "
            "the transition"
        )

    # Check that one complete visible-side group can trigger the exercise.
    state_machine_data = exercise_data["state_machine"]
    first_phase = state_machine_data["start_phase"]
    state_config = state_machine_data["states"][first_phase]
    guard_groups = get_guard_groups(
        first_phase,
        state_config
    )

    if not guard_groups:
        raise AssertionError("Exercise has no guard groups")

    exercise_machine = RepStateMachine(
        first_phase,
        state_machine_data["min_rep_duration"],
        state_machine_data["states"]
    )

    exercise_angles = {
        name: None
        for name in exercise_data["angles"]
    }

    for guard in guard_groups[0]:
        set_guard_value(exercise_angles, guard)

    exercise_machine.update(
        exercise_angles,
        timestamp=0.0
    )

    if exercise_machine.current_state != first_phase:
        raise AssertionError(
            "A complete visible-side group did not trigger the exercise"
        )

    # The old single-guard format must be rejected.
    legacy_config = {
        "idle": {"guard_groups": [["left_arm < 100"]]},
        "concentric": {
            "guards": ["left_arm < 100", "right_arm < 100"]
        },
        "lockout": {"guard_groups": [["left_arm < 80"]]},
        "eccentric": {"guard_groups": [["left_arm > 120"]]},
    }

    try:
        RepStateMachine("concentric", 1.5, legacy_config)

    except KeyError as error:
        if "guard_groups" not in str(error):
            raise AssertionError(
                "Legacy guard configuration raised an unexpected error"
            ) from error

    else:
        raise AssertionError(
            "Legacy 'guards' configuration should be rejected"
        )

    print(
        "[PASS] Guard groups: AND within groups, OR between groups, "
        "single-side tracking, and missing-angle handling"
    )


def get_state_sequence(state_machine):
    """Return the states required to complete one repetition."""
    sequence = []

    next_state = state_machine.state_transitions[
        state_machine.current_state
    ]

    while True:
        sequence.append(next_state)

        if next_state == "idle":
            return sequence

        next_state = state_machine.state_transitions[next_state]

        if len(sequence) > len(state_machine.state_transitions):
            raise RuntimeError(
                "Could not determine a complete rep sequence"
            )


def get_set_summary_lines(summary, limit=3):
    """Format the compact aggregated set summary for text displays."""
    completed = summary["completed_reps"]

    if completed == 0:
        return ["No completed repetitions."]

    score = summary["score"]
    score_text = (
        "unavailable"
        if score is None
        else f"{score:.1f}/100"
    )

    grade_text = summary.get("grade") or "unavailable"
    lines = [
        f"Set form score: {score_text} ({grade_text})",
        (
            f"Repetitions: {summary['valid_reps']}/{completed} valid; "
            f"{summary['scored_reps']} scored."
        ),
    ]

    if summary["partially_assessed_reps"]:
        lines.append(
            "Partially assessed repetitions: "
            f"{summary['partially_assessed_reps']}."
        )

    if summary["insufficient_reps"]:
        lines.append(
            "Insufficiently assessed repetitions: "
            f"{summary['insufficient_reps']}."
        )

    issues = summary["priority_issues"]

    if not issues:
        if summary["scored_reps"] == 0:
            lines.append(
                "Insufficient measurements to assess recurring "
                "form issues."
            )
        else:
            lines.append(
                "No weighted form issues were identified in "
                "assessed criteria."
            )

        return lines

    lines.append("Main areas for improvement:")

    for index, issue in enumerate(
        issues[:limit],
        start=1
    ):
        lines.append(
            f"{index}. {issue['message']} "
            f"({issue['occurrences']}/{issue['assessed_reps']} "
            f"assessed reps, {issue['frequency']:.0f}%; "
            f"average score impact "
            f"{issue['average_score_impact']:.1f})."
        )

    remaining = len(issues) - limit

    if remaining > 0:
        lines.append(
            f"{remaining} additional issues not shown."
        )

    return lines


def print_criterion_scores(rep_result, indent="    "):
    """Print individual criterion scores to make low scores diagnosable."""
    for name, criterion in rep_result.get("criteria", {}).items():
        score = criterion.get("score")
        score_text = "not assessed" if score is None else f"{score:.1f}/100"
        print(f"{indent}{name}: {score_text}")


def print_set_summary(summary, indent="  "):
    """Print an aggregated summary without exposing measurement history."""
    for line in get_set_summary_lines(summary):
        print(f"{indent}{line}")


def run_demo(exercise, exercise_data, warning_system, delay):
    """Run scripted integration tests with simulated angle dictionaries."""
    from exercises.threshold import Threshold
    from form_scoring.form_scorer import FormScorer

    print("\nRunning scripted tests (no webcam required).")
    print(
        "[INFO] This demo deliberately injects threshold faults to test "
        "warning detection; its low form score is expected, not a clean-form baseline."
    )

    test_analyser(exercise)
    test_world_angle_calculation()
    test_guard_group_logic(exercise_data)

    state_machine = exercise.state_machine
    form_scorer = FormScorer(
        exercise.thresholds,
        endpoints=exercise.endpoints
    )
    set_feedback = SetFeedbackAccumulator()

    targets = get_state_sequence(state_machine)

    print("\nState transitions:")

    final_thresholds = []
    final_alert = None
    final_angle_values = None
    demo_timestamp = time.monotonic()

    for step, target_state in enumerate(targets, start=1):
        angle_values = make_angles(
            exercise,
            exercise_data,
            target_state
        )
        old_state = state_machine.current_state

        final_angle_values = angle_values

        final_thresholds = exercise.check_thresholds(
            angle_values,
            timestamp=demo_timestamp
        )

        triggered_alert = warning_system.alert(
            final_thresholds,
            timestamp=demo_timestamp
        )

        event = exercise.update_state_machine(
            angle_values,
            timestamp=demo_timestamp
        )

        if event is not None and event["type"] == "start":
            form_scorer.start_rep(
                event["rep_number"],
                event["start_time"]
            )

        form_scorer.update_sample(
            angle_values,
            exercise.get_scoring_states(),
            demo_timestamp
        )

        if event is not None and event["type"] == "complete":
            rep_result = form_scorer.finish_rep(
                event["rep"]
            )
            set_feedback.add_repetition(rep_result)

            score = rep_result["score"]
            score_text = (
                "unavailable"
                if score is None
                else f"{score:.1f}/100"
            )

            print(
                f"  Rep {event['rep']['rep_number']}: {score_text}"
            )
            print_criterion_scores(rep_result)

            del rep_result

        if state_machine.current_state != target_state:
            raise AssertionError(
                f"Expected {target_state}; state remained "
                f"{state_machine.current_state}"
            )

        final_alert = warning_system.current_alert

        if triggered_alert is not None:
            print(
                f"  Alert [{triggered_alert['severity']}]: "
                f"{triggered_alert['message']}"
            )

        print(
            f"  {step}. {old_state} -> {state_machine.current_state}"
            f" | thresholds: {len(final_thresholds)}"
            f" | reps: {exercise.rep_count}"
        )

        if delay > 0 and target_state != "idle":
            time.sleep(delay)
            sample_offset = 0.1

            while sample_offset < delay:
                sample_time = demo_timestamp + sample_offset

                final_thresholds = exercise.check_thresholds(
                    angle_values,
                    timestamp=sample_time
                )

                warning_system.alert(
                    final_thresholds,
                    timestamp=sample_time
                )

                form_scorer.update_sample(
                    angle_values,
                    exercise.get_scoring_states(),
                    sample_time
                )

                sample_offset += 0.1

        demo_timestamp += max(delay, 0.1)

    if exercise.rep_count != 1:
        raise AssertionError(
            f"Expected 1 repetition, got {exercise.rep_count}"
        )

    rep = state_machine.reps[-1]

    print(
        f"\n[PASS] Rep recorded: {rep['duration']:.2f}s; "
        f"valid={rep['valid']}"
    )

    if delay == 0 and rep["valid"]:
        raise AssertionError(
            "Zero-delay demo should produce an invalid rep"
        )

    if delay >= 0.5 and not rep["valid"]:
        print(
            "[WARNING] Rep was too short; increase --demo-delay"
        )

    set_summary = build_set_summary(
        set_feedback.get_statistics()
    )

    if set_summary["completed_reps"]:
        print_set_summary(set_summary)

    if exercise.thresholds:
        if not final_thresholds or final_alert is None:
            raise AssertionError(
                "Threshold/warning test did not produce an alert"
            )

        print(
            "[PASS] Threshold detection and warning-pattern selection"
        )

        form_threshold = next(
            (
                threshold
                for threshold in final_thresholds
                if threshold.get_severity() == "FORM"
            ),
            None
        )

        if (
            form_threshold is not None
            and "DANGER" in warning_system.alert_values
        ):
            danger_threshold = Threshold(
                "synthetic_danger",
                "left_arm",
                0,
                "min",
                "Synthetic priority test",
                "DANGER"
            )

            warning_system.alert(
                [form_threshold, danger_threshold],
                timestamp=demo_timestamp + 0.01
            )

            priority_alert = warning_system.current_alert

            if priority_alert["severity"] != "DANGER":
                raise AssertionError(
                    "DANGER did not take priority over FORM"
                )

            print(
                "[PASS] Warning priority: DANGER outranks FORM"
            )

    else:
        print(
            "[SKIP] Threshold tests: this exercise has no thresholds"
        )

    print("\nDemo completed.")


def draw_overlay(
    cv2,
    frame,
    exercise,
    angle_values,
    alert,
    fps=None,
    last_rep_score=None,
    has_completed_rep=False,
    current_rep_score=None,
    rep_is_active=False,
):
    """Draw exercise state, reps, angles, frame rate and active warning."""
    lines = [
        f"Exercise: {exercise.name}",
        f"State: {exercise.current_state}",
        f"Reps: {exercise.rep_count}"
    ]

    if fps is not None:
        lines.append(
            f"FPS: {fps:.1f} (target: {TARGET_DISPLAY_FPS})"
        )

    if rep_is_active:
        if current_rep_score is None:
            lines.append("Provisional rep: not assessed")
        else:
            lines.append(f"Provisional rep: {current_rep_score:.1f}/100")
    elif has_completed_rep:
        if last_rep_score is None:
            lines.append("Last rep: not assessed")
        else:
            lines.append(f"Last rep: {last_rep_score:.1f}/100")

    for name, value in angle_values.items():
        display_value = (
            "N/A"
            if value is None
            else f"{value:.1f} deg"
        )
        lines.append(f"{name}: {display_value}")

    if alert is not None:
        lines.append(
            f"{alert['severity']}: {alert['message']}"
        )

    y_position = 25

    for index, line in enumerate(lines):
        colour = (255, 255, 255)

        if alert is not None and index == len(lines) - 1:
            colour = (0, 165, 255)

        cv2.putText(
            frame,
            line[:85],
            (12, y_position),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            colour,
            2,
            cv2.LINE_AA
        )

        y_position += 24


def run_live(
    exercise,
    warning_system,
    camera_index,
    model_complexity=POSE_MODEL_COMPLEXITY,
    filter_beta=ONE_EURO_BETA,
    filter_min_cutoff=ONE_EURO_MIN_CUTOFF_HZ,
    mediapipe_smoothing=False,
    target_reps=None,
    weight_kg=None,
):
    """Run the analyser and exercise components using a live webcam."""
    from form_scoring.form_scorer import FormScorer
    from joint_analysis.analyser import Analyser

    form_scorer = FormScorer(
        exercise.thresholds,
        endpoints=exercise.endpoints
    )

    set_feedback = SetFeedbackAccumulator()
    last_rep_score = None
    has_completed_rep = False
    danger_abort_active = False
    end_reason = "manual_stop"

    try:
        import cv2
        import mediapipe as mp

    except ImportError as error:
        raise RuntimeError(
            "Live mode requires OpenCV and MediaPipe. "
            "Install requirements.txt or run with --demo."
        ) from error

    pose_model = mp.solutions.pose.Pose(
        static_image_mode=False,
        model_complexity=model_complexity,
        smooth_landmarks=mediapipe_smoothing,
        min_detection_confidence=POSE_MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=POSE_MIN_TRACKING_CONFIDENCE
    )

    # Use DirectShow on Windows to avoid webcam backend issues.
    if sys.platform.startswith("win"):
        camera = cv2.VideoCapture(
            camera_index,
            cv2.CAP_DSHOW
        )
    else:
        camera = cv2.VideoCapture(camera_index)

    try:
        if not camera.isOpened():
            raise RuntimeError(
                f"Could not open camera {camera_index}"
            )

        camera.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            FRAME_WIDTH
        )
        camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            FRAME_HEIGHT
        )

        analyser = Analyser(
            pose_model,
            exercise.angles,
            filter_beta=filter_beta,
            filter_min_cutoff=filter_min_cutoff
        )

        fps = None
        previous_frame_start = None

        print(
            "\nLive set started. Press Q in the video window to end it."
        )
        if target_reps is not None:
            print(f"Target repetitions: {target_reps}")
        if weight_kg is not None:
            print(f"Weight: {weight_kg:g} kg")
        print(
            f"MediaPipe complexity: {model_complexity}; "
            f"landmark smoothing: {mediapipe_smoothing}; "
            f"One Euro beta: {filter_beta}"
        )

        while True:
            frame_start = time.perf_counter()

            if previous_frame_start is not None:
                frame_interval = (
                    frame_start - previous_frame_start
                )

                if frame_interval > 0:
                    fps = 1.0 / frame_interval

            previous_frame_start = frame_start

            success, frame = camera.read()

            if not success:
                print("Could not read camera frame; stopping.")
                end_reason = "camera_error"
                break

            # Analyse the original frame so left/right landmark labels remain
            # consistent. Mirroring is applied only after pose drawing.
            rgb_frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            analyser.update_results(rgb_frame)
            # Use one timestamp for filtering, thresholds, rep transitions,
            # and scoring so every component evaluates the same camera sample.
            sample_time = time.monotonic()
            angle_values = analyser.get_angle_values(sample_time)

            thresholds = exercise.check_thresholds(
                angle_values,
                timestamp=sample_time
            )

            triggered_alert = warning_system.alert(
                thresholds,
                timestamp=sample_time
            )

            # Once DANGER has ended the set, keep analysing the pose and
            # updating thresholds, but do not allow another repetition to start.
            # This lets the DANGER warning repeat until the condition clears.
            if not danger_abort_active:
                event = exercise.update_state_machine(
                    angle_values,
                    timestamp=sample_time
                )

                if event is not None and event["type"] == "start":
                    form_scorer.start_rep(
                        event["rep_number"],
                        event["start_time"]
                    )

                form_scorer.update_sample(
                    angle_values,
                    exercise.get_scoring_states(),
                    sample_time
                )

                if event is not None and event["type"] == "incomplete":
                    rep = event["rep"]
                    if form_scorer.is_active and rep["duration"] > 0:
                        form_scorer.finish_rep(rep)
                    else:
                        form_scorer.reset()
                    print(
                        f"Rep attempt {rep['rep_number']} incomplete: "
                        f"{rep['end_reason']}"
                    )

                if event is not None and event["type"] == "complete":
                    rep = event["rep"]

                    rep_result = form_scorer.finish_rep(rep)
                    set_feedback.add_repetition(rep_result)

                    last_rep_score = rep_result["score"]
                    has_completed_rep = True

                    status = (
                        "valid"
                        if rep_result["valid"]
                        else "invalid"
                    )

                    score_text = (
                        "unavailable"
                        if last_rep_score is None
                        else f"{last_rep_score:.1f}/100"
                    )

                    print(
                        f"Rep {rep['rep_number']}: "
                        f"{rep['duration']:.2f}s ({status}); "
                        f"form={score_text}"
                    )
                    print_criterion_scores(rep_result)

                    # The accumulator has consumed the result. Keep only the
                    # numerical score for the live overlay.
                    del rep_result

            alert = warning_system.current_alert

            if triggered_alert is not None:
                print(
                    f"[{triggered_alert['severity']}] "
                    f"{triggered_alert['message']}"
                )

            # Draw landmarks in the original image coordinate system first.
            annotated_frame = frame.copy()
            results = analyser.get_results()

            if results is not None and results.pose_landmarks:
                mp.solutions.drawing_utils.draw_landmarks(
                    annotated_frame,
                    results.pose_landmarks,
                    mp.solutions.pose.POSE_CONNECTIONS,
                    landmark_drawing_spec=(
                        mp.solutions.drawing_styles
                        .get_default_pose_landmarks_style()
                    )
                )

            # Mirror the completed image for a familiar front-facing display.
            display = cv2.flip(
                annotated_frame,
                1
            )

            current_rep_score = (
                None
                if danger_abort_active
                else form_scorer.get_current_score(sample_time)
            )
            draw_overlay(
                cv2,
                display,
                exercise,
                angle_values,
                alert,
                fps,
                last_rep_score,
                has_completed_rep,
                current_rep_score,
                form_scorer.is_active,
            )

            cv2.imshow(
                "RackForm - Live Analysis",
                display
            )

            key = cv2.waitKey(1) & 0xFF

            # DANGER immediately ends the set, but the camera remains active
            # in a safety-monitoring state until every DANGER condition clears.
            # WarningSystem can therefore repeat the alert at its configured
            # interval instead of stopping after a single notification.
            danger_is_active = any(
                threshold.get_severity() == "DANGER"
                for threshold in thresholds
            )

            if danger_is_active and not danger_abort_active:
                incomplete_event = exercise.state_machine.abort(
                    sample_time,
                    reason="danger_abort",
                )
                if incomplete_event is not None and form_scorer.is_active:
                    rep = incomplete_event["rep"]
                    if rep["duration"] > 0:
                        form_scorer.finish_rep(rep)
                    else:
                        form_scorer.reset()
                danger_abort_active = True
                end_reason = "danger_abort"
                print(
                    "DANGER warning: set ended. Monitoring continues until "
                    "the DANGER condition clears; press Q to exit sooner."
                )

            elif danger_abort_active and not danger_is_active:
                print(
                    "DANGER condition cleared. Safety monitoring stopped; "
                    "the set remains ended."
                )
                break

            if key == ord("q"):
                if not danger_abort_active:
                    incomplete_event = exercise.state_machine.abort(
                        sample_time,
                        reason="manual_set_end",
                    )
                    if incomplete_event is not None and form_scorer.is_active:
                        rep = incomplete_event["rep"]
                        if rep["duration"] > 0:
                            form_scorer.finish_rep(rep)
                        else:
                            form_scorer.reset()
                    end_reason = "manual_stop"
                break

            if (
                not danger_abort_active
                and target_reps is not None
                and exercise.rep_count >= target_reps
            ):
                end_reason = "target_reached"
                break

    finally:
        # Ensure any still-open attempt is retained if the camera fails or
        # another ordinary loop exit occurs.
        if form_scorer.is_active:
            incomplete_event = exercise.state_machine.abort(
                time.monotonic(),
                reason="set_ended",
            )
            if incomplete_event is not None:
                rep = incomplete_event["rep"]
                if rep["duration"] > 0:
                    form_scorer.finish_rep(rep)
                else:
                    form_scorer.reset()
            else:
                form_scorer.reset()

        camera.release()
        pose_model.close()
        cv2.destroyAllWindows()

    set_summary = build_set_summary(set_feedback.get_statistics())
    set_record = {
        "exercise": exercise.name,
        "weight_kg": weight_kg,
        "target_reps": target_reps,
        "completed_reps": exercise.rep_count,
        "recorded_attempts": exercise.attempt_count,
        "end_reason": end_reason,
        "form_score": set_summary["score"],
        "form_grade": set_summary["grade"],
    }

    print("\nSet record:")
    print(f"  Exercise: {set_record['exercise']}")
    if weight_kg is not None:
        print(f"  Weight: {weight_kg:g} kg")
    if target_reps is not None:
        print(f"  Target reps: {target_reps}")
    print(
        f"  Completed reps: {exercise.rep_count}; "
        f"recorded attempts: {exercise.attempt_count}"
    )
    print(f"  End reason: {end_reason}")

    if set_summary["completed_reps"]:
        print_set_summary(set_summary)

    return set_record


def main():
    """Load components and run the demo or live integration test."""
    args = parse_args()

    if not math.isfinite(args.demo_delay) or args.demo_delay < 0:
        print(
            "Error: --demo-delay must be finite and non-negative",
            file=sys.stderr
        )
        return 2

    if not math.isfinite(args.filter_beta) or args.filter_beta < 0:
        print(
            "Error: --filter-beta must be finite and non-negative",
            file=sys.stderr
        )
        return 2

    if (
        not math.isfinite(args.filter_min_cutoff)
        or args.filter_min_cutoff <= 0
    ):
        print(
            "Error: --filter-min-cutoff must be finite and positive",
            file=sys.stderr
        )
        return 2

    if args.target_reps is not None and args.target_reps < 1:
        print("Error: --target-reps must be at least 1", file=sys.stderr)
        return 2

    if args.weight is not None and (not math.isfinite(args.weight) or args.weight < 0):
        print("Error: --weight must be finite and non-negative", file=sys.stderr)
        return 2

    try:
        exercise, exercise_data, warning_system = load_components(
            args.exercise
        )

        if args.demo:
            run_demo(
                exercise,
                exercise_data,
                warning_system,
                args.demo_delay
            )

        else:
            run_live(
                exercise,
                warning_system,
                args.camera,
                model_complexity=args.model_complexity,
                filter_beta=args.filter_beta,
                filter_min_cutoff=args.filter_min_cutoff,
                mediapipe_smoothing=args.mediapipe_smoothing,
                target_reps=args.target_reps,
                weight_kg=args.weight,
            )

    except (
        OSError,
        json.JSONDecodeError,
        KeyError,
        AttributeError,
        TypeError,
        ValueError,
        RuntimeError,
        AssertionError
    ) as error:
        print(
            f"\nTest runner stopped: {error}",
            file=sys.stderr
        )
        return 1

    except KeyboardInterrupt:
        print("\nTest stopped by user.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
