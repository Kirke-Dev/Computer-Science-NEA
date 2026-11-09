"""Temporary integration-test runner for RackForm.

Run from the RackForm directory:
    python src/main.py --demo
    python src/main.py --demo --demo-delay 0
    python src/main.py
"""

import argparse
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXERCISE_DIR = PROJECT_ROOT / "exercises" / "templates"
ALERTS_FILE = PROJECT_ROOT / "warning_systems" / "alerts.json"
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="RackForm temporary integration tester"
    )
    parser.add_argument(
        "--exercise",
        default="test",
        help="Exercise template name or JSON file path"
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Camera index in live mode"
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
        default=2,
        help="MediaPipe pose model complexity (default: 2)"
    )
    parser.add_argument(
        "--filter-beta",
        type=float,
        default=0.02,
        help="One Euro filter responsiveness (default: 0.02)"
    )
    parser.add_argument(
        "--filter-min-cutoff",
        type=float,
        default=1.0,
        help="One Euro filter minimum cutoff frequency (default: 1.0)"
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
        raise FileNotFoundError(f"Cannot find exercise template: {path}")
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

    print(f"Loaded exercise: {exercise.name} ({exercise.id})")
    print(
        f"Loaded {len(exercise.angles)} angles and "
        f"{len(exercise.thresholds)} thresholds"
    )
    print(f"Loaded {len(warning_system.alert_values)} warning severities")
    return exercise, exercise_data, warning_system


class FakePoseModel:
    """Provide simulated MediaPipe-like landmarks for analyser tests."""

    def __init__(self, pose_detected=True):
        self.pose_detected = pose_detected

    def process(self, _frame):
        if not self.pose_detected:
            return SimpleNamespace(pose_landmarks=None)

        landmarks = [
            SimpleNamespace(
                x=0.02 * index,
                y=0.015 * ((index * index) % 11),
                z=0.01 * ((index * 3) % 7),
                visibility=1.0
            )
            for index in range(33)
        ]
        pose_landmarks = SimpleNamespace(landmark=landmarks)
        return SimpleNamespace(pose_landmarks=pose_landmarks)


def test_analyser(exercise):
    """Test angle calculation, filtering and missing-pose handling."""
    from joint_analysis.analyser import Analyser

    analyser = Analyser(FakePoseModel(), exercise.angles)
    analyser.update_results(None)
    angle_values = analyser.get_angle_values()

    expected_names = {angle.name for angle in exercise.angles}
    if set(angle_values) != expected_names:
        raise AssertionError("Analyser returned unexpected angle names")
    if any(value is None for value in angle_values.values()):
        raise AssertionError("Analyser failed to calculate an angle")

    no_pose_model = FakePoseModel(pose_detected=False)
    no_pose_analyser = Analyser(no_pose_model, exercise.angles)
    no_pose_analyser.update_results(None)
    missing_values = no_pose_analyser.get_angle_values()

    if any(value is not None for value in missing_values.values()):
        raise AssertionError(
            "Analyser should return None when no pose is detected"
        )

    print("[PASS] Analyser: angle calculation, filtering and no-pose handling")


def test_angle_scaling():
    """Test image-dimension scaling and the use of the depth coordinate."""
    import math

    from joint_analysis.analysis_math import calculate_angle

    width = 640
    height = 480

    # These points form an angle of approximately 116.565 degrees in pixels.
    point_a = SimpleNamespace(
        x=100 / width,
        y=100 / height,
        z=0.0
    )
    point_b = SimpleNamespace(
        x=100 / width,
        y=200 / height,
        z=0.0
    )
    point_c = SimpleNamespace(
        x=200 / width,
        y=250 / height,
        z=0.0
    )
    angle = calculate_angle(point_a, point_b, point_c, width, height)
    if not math.isclose(angle, 116.565, abs_tol=0.01):
        raise AssertionError(
            f"Image-scaled angle was incorrect: {angle}"
        )

    # This right angle exists across X and Z, so it tests the 3D component.
    depth_point = SimpleNamespace(x=0.0, y=0.0, z=100 / width)
    vertex = SimpleNamespace(x=0.0, y=0.0, z=0.0)
    horizontal_point = SimpleNamespace(
        x=100 / width,
        y=0.0,
        z=0.0
    )
    depth_angle = calculate_angle(
        depth_point,
        vertex,
        horizontal_point,
        width,
        height
    )
    if not math.isclose(depth_angle, 90.0, abs_tol=0.01):
        raise AssertionError(
            f"3D depth component was not included: {depth_angle}"
        )

    print("[PASS] Angle calculation: image scaling and 3D depth")


def get_guard_groups(state_config):
    """Return guard groups, converting the older format when necessary."""
    if "guard_groups" in state_config:
        return state_config["guard_groups"]
    return [[guard] for guard in state_config.get("guards", [])]


def set_guard_value(values, guard):
    """Set an angle to a value that satisfies one guard."""
    angle_name, operator, raw_limit = guard.split()
    limit = float(raw_limit)
    if operator == "<":
        values[angle_name] = limit - 5
    elif operator == ">":
        values[angle_name] = limit + 5
    else:
        raise ValueError(f"Unsupported guard operator: {operator}")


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
            raise ValueError(f"Unknown threshold type: {threshold['type']}")

    state_config = exercise_data["state_machine"]["states"][target_state]
    guard_groups = get_guard_groups(state_config)
    if not guard_groups:
        raise ValueError(f"State '{target_state}' has no guard groups")

    # One fully satisfied group is enough to trigger the transition.
    for guard in guard_groups[0]:
        set_guard_value(values, guard)

    return values


def test_guard_group_logic(exercise_data):
    """Test AND conditions, OR alternatives and missing-angle handling."""
    from exercises.state_machine import RepStateMachine

    states = {
        "concentric": {
            "guard_groups": [
                ["left_knee < 100", "left_hip < 110"],
                ["right_knee < 100", "right_hip < 110"]
            ]
        }
    }

    machine = RepStateMachine("concentric", 1.5, states)
    angles = {
        "left_knee": 80,
        "left_hip": None,
        "right_knee": None,
        "right_hip": None
    }
    machine.update(angles)
    if machine.current_state != "idle":
        raise AssertionError(
            "A partial guard group should not trigger a transition"
        )

    # A complete right-side group should work even when the left side is lost.
    angles["right_knee"] = 90
    angles["right_hip"] = 100
    machine.update(angles)
    if machine.current_state != "concentric":
        raise AssertionError(
            "A complete alternative guard group did not trigger a transition"
        )

    # Check that one complete side can trigger the exercise's first phase.
    state_machine_data = exercise_data["state_machine"]
    first_phase = state_machine_data["start_phase"]
    state_config = state_machine_data["states"][first_phase]
    guard_groups = get_guard_groups(state_config)
    if not guard_groups:
        raise AssertionError("Exercise has no guard groups")

    exercise_machine = RepStateMachine(
        first_phase,
        state_machine_data["min_rep_duration"],
        state_machine_data["states"]
    )
    exercise_angles = {
        name: None for name in exercise_data["angles"]
    }
    for guard in guard_groups[0]:
        set_guard_value(exercise_angles, guard)
    exercise_machine.update(exercise_angles)
    if exercise_machine.current_state != first_phase:
        raise AssertionError(
            "A complete visible-side group did not trigger the exercise"
        )

    # Keep older templates working: each legacy guard remains an OR option.
    legacy_machine = RepStateMachine(
        "concentric",
        1.5,
        {
            "concentric": {
                "guards": ["left_arm < 100", "right_arm < 100"]
            }
        }
    )
    legacy_machine.update({"left_arm": None, "right_arm": 80})
    if legacy_machine.current_state != "concentric":
        raise AssertionError("Legacy guard format is no longer supported")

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
            raise RuntimeError("Could not determine a complete rep sequence")


def run_demo(exercise, exercise_data, warning_system, delay):
    """Run integration tests with simulated angle dictionaries."""
    from exercises.threshold import Threshold

    print("\nRunning scripted tests (no webcam required).")
    test_analyser(exercise)
    test_angle_scaling()
    test_guard_group_logic(exercise_data)

    state_machine = exercise.state_machine
    targets = get_state_sequence(state_machine)
    print("\nState transitions:")
    previous_alert = None
    final_thresholds = []
    final_alert = None

    for step, target_state in enumerate(targets, start=1):
        angle_values = make_angles(exercise, exercise_data, target_state)
        old_state = state_machine.current_state
        exercise.update_state_machine(angle_values)

        if state_machine.current_state != target_state:
            raise AssertionError(
                f"Expected {target_state}; state remained "
                f"{state_machine.current_state}"
            )

        final_thresholds = exercise.check_thresholds(angle_values)
        final_alert = warning_system.alert(final_thresholds)
        if final_alert is None:
            alert_key = None
        else:
            alert_key = (final_alert["severity"], final_alert["message"])
            if alert_key != previous_alert:
                print(f"  Alert [{alert_key[0]}]: {alert_key[1]}")
        previous_alert = alert_key

        print(
            f"  {step}. {old_state} -> {state_machine.current_state}"
            f" | thresholds: {len(final_thresholds)}"
            f" | reps: {exercise.rep_count}"
        )

        if delay > 0 and target_state != "idle":
            time.sleep(delay)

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
        raise AssertionError("Zero-delay demo should produce an invalid rep")
    if delay >= 0.5 and not rep["valid"]:
        print("[WARNING] Rep was too short; increase --demo-delay")

    if exercise.thresholds:
        if not final_thresholds or final_alert is None:
            raise AssertionError(
                "Threshold/warning test did not produce an alert"
            )
        print("[PASS] Threshold detection and warning-pattern selection")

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
                "DANGER",
                None
            )
            priority_alert = warning_system.alert(
                [form_threshold, danger_threshold]
            )
            if priority_alert["severity"] != "DANGER":
                raise AssertionError("DANGER did not take priority over FORM")
            print("[PASS] Warning priority: DANGER outranks FORM")
    else:
        print("[SKIP] Threshold tests: this exercise has no thresholds")

    print("\nDemo completed.")


def draw_overlay(cv2, frame, exercise, angle_values, alert, fps=None):
    """Draw exercise state, reps, angles, frame rate and active warning."""
    lines = [
        f"Exercise: {exercise.name}",
        f"State: {exercise.current_state}",
        f"Reps: {exercise.rep_count}"
    ]
    if fps is not None:
        lines.append(f"FPS: {fps:.1f} (target: 15)")
    for name, value in list(angle_values.items())[:4]:
        display_value = "N/A" if value is None else f"{value:.1f} deg"
        lines.append(f"{name}: {display_value}")

    if alert is not None:
        lines.append(f"{alert['severity']}: {alert['message']}")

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
    model_complexity=2,
    filter_beta=0.02,
    filter_min_cutoff=1.0,
    mediapipe_smoothing=False
):
    """Run the analyser and exercise components using a live webcam."""
    from joint_analysis.analyser import Analyser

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
        min_detection_confidence=0.6,
        min_tracking_confidence=0.7
    )

    # Use DirectShow on Windows to avoid webcam backend issues.
    if sys.platform.startswith("win"):
        camera = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
    else:
        camera = cv2.VideoCapture(camera_index)

    try:
        if not camera.isOpened():
            raise RuntimeError(f"Could not open camera {camera_index}")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        analyser = Analyser(
            pose_model,
            exercise.angles,
            frame_width=FRAME_WIDTH,
            frame_height=FRAME_HEIGHT,
            filter_beta=filter_beta,
            filter_min_cutoff=filter_min_cutoff
        )
        previous_alert = None
        previous_rep_count = exercise.rep_count
        fps = None
        previous_frame_start = None

        print("\nLive test started. Press Q in the video window to quit.")
        print(
            f"MediaPipe complexity: {model_complexity}; "
            f"landmark smoothing: {mediapipe_smoothing}; "
            f"One Euro beta: {filter_beta}"
        )

        while True:
            frame_start = time.perf_counter()
            if previous_frame_start is not None:
                frame_interval = frame_start - previous_frame_start
                if frame_interval > 0:
                    fps = 1.0 / frame_interval
            previous_frame_start = frame_start

            success, frame = camera.read()
            if not success:
                print("Could not read camera frame; stopping.")
                break

            # Analyse the original frame so left/right landmark labels remain
            # consistent. Mirroring is applied only after pose drawing.
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            analyser.update_results(rgb_frame)
            angle_values = analyser.get_angle_values()

            exercise.update_state_machine(angle_values)
            thresholds = exercise.check_thresholds(angle_values)
            alert = warning_system.alert(thresholds)

            if alert is None:
                previous_alert = None
            else:
                alert_key = (alert["severity"], alert["message"])
                if alert_key != previous_alert:
                    print(f"[{alert_key[0]}] {alert_key[1]}")
                previous_alert = alert_key

            if exercise.rep_count > previous_rep_count:
                rep = exercise.state_machine.reps[-1]
                status = "valid" if rep["valid"] else "invalid"
                print(
                    f"Rep {rep['rep_number']}: "
                    f"{rep['duration']:.2f}s ({status})"
                )
            previous_rep_count = exercise.rep_count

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
            display = cv2.flip(annotated_frame, 1)

            draw_overlay(
                cv2,
                display,
                exercise,
                angle_values,
                alert,
                fps
            )
            cv2.imshow("RackForm - Component Test", display)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camera.release()
        pose_model.close()
        cv2.destroyAllWindows()


def main():
    """Load components and run the demo or live integration test."""
    args = parse_args()
    if args.demo_delay < 0:
        print("Error: --demo-delay cannot be negative", file=sys.stderr)
        return 2
    if args.filter_beta < 0:
        print("Error: --filter-beta cannot be negative", file=sys.stderr)
        return 2
    if args.filter_min_cutoff <= 0:
        print(
            "Error: --filter-min-cutoff must be positive",
            file=sys.stderr
        )
        return 2

    try:
        exercise, exercise_data, warning_system = load_components(
            args.exercise
        )
        if args.demo:
            run_demo(exercise, exercise_data, warning_system, args.demo_delay)
        else:
            run_live(
                exercise,
                warning_system,
                args.camera,
                model_complexity=args.model_complexity,
                filter_beta=args.filter_beta,
                filter_min_cutoff=args.filter_min_cutoff,
                mediapipe_smoothing=args.mediapipe_smoothing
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
        print(f"\nTest runner stopped: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nTest stopped by user.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
