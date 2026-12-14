import time

from exercises.exercise_loader import load_exercise
from warning_systems.warning_system_loader import load_warning_systems
from joint_analysis.analyser import Analyser
from form_scoring.form_scorer import FormScorer
from feedback.set_accumulator import SetFeedbackAccumulator
from feedback.set_summary import build_set_summary

class RackFormController:
    """Coordinate the permanent operation of RackForm."""

    def __init__(self, model):
        """Initialise components that persist throughout application use."""
        self._model = model
        self.warning_system = load_warning_systems()

        self.exercise = None
        self.analyser = None
        self.form_scorer = None
        self.set_accumulator = None

        # Exercise ID -> list of completed set summaries.
        self.__sets_by_exercise = {}

    @property
    def total_sets(self):
        """Return the total number of recorded sets."""
        return sum(
            len(summaries)
            for summaries in self.__sets_by_exercise.values()
        )

    @property
    def exercise_sets(self):
        """Return the recorded set count for the current exercise."""
        if self.exercise is None:
            return 0

        return len(
            self.__sets_by_exercise.get(self.exercise.id, ())
        )

    def __require_active_set(self):
        """Ensure the exercise and set scoring infrastructure exist."""
        if (
            self.exercise is None
            or self.form_scorer is None
            or self.set_accumulator is None
        ):
            raise RuntimeError("A set must be initialised first")

    def get_set_summaries(self, exercise_id=None):
        """Retrieve recorded summaries for an exercise."""
        if exercise_id is None:
            if self.exercise is None:
                return ()

            exercise_id = self.exercise.id

        return tuple(
            self.__sets_by_exercise.get(exercise_id, ())
        )
    def _get_danger_thresholds(self, active_thresholds):
        """Return all currently active DANGER thresholds."""
        return tuple(
            threshold
            for threshold in active_thresholds
            if threshold.get_severity() == "DANGER"
        )

    def initialise_exercise(self, exercise_filename):
        """Load an exercise and initialise its analysis infrastructure."""
        if self.set_accumulator is not None:
            raise RuntimeError(
                "Finish the current set before changing exercise"
            )

        self.exercise = load_exercise(exercise_filename)
        self.analyser = Analyser(self._model, self.exercise)

        self.__sets_by_exercise.setdefault(self.exercise.id, [])

    def initialise_set(self):
        """Initialise fresh scoring and repetition infrastructure for a set."""
        if self.exercise is None:
            raise RuntimeError("An exercise must be initialised first")

        if self.set_accumulator is not None:
            raise RuntimeError("The current set must be finished first")

        # Reset the state machine and all threshold timing states.
        self.exercise.reset_for_set()

        # Clear any warning selection/cooldown carried over from the last set.
        self.warning_system.alert([], timestamp=time.monotonic())

        self.form_scorer = FormScorer(
            thresholds=self.exercise.thresholds,
            endpoints=self.exercise.endpoints
        )

        self.set_accumulator = SetFeedbackAccumulator()

    def start_rep(self, rep_number, start_time):
        """Initialise scoring for a new repetition."""
        self.__require_active_set()

        self.form_scorer.start_rep(rep_number, start_time)

    def finish_rep(self, rep):
        """Score a completed repetition and update set statistics."""
        self.__require_active_set()

        if not rep.get("completed", False):
            raise ValueError("Only completed repetitions can be scored")

        result = self.form_scorer.finish_rep(rep)
        self.set_accumulator.add_repetition(result)
        return result

    def _analyse_frame(self, rgb_frame, timestamp):
        """Run pose analysis and return the current joint angles."""
        self.analyser.update_results(rgb_frame)
        return self.analyser.get_angle_values(timestamp)

    def _update_thresholds(self, angle_values, timestamp):
        """Evaluate all exercise thresholds for the current frame."""
        return self.exercise.check_thresholds(angle_values, timestamp=timestamp)

    def _update_warnings(self, active_thresholds, timestamp):
        """Pass active thresholds to the warning system."""
        return self.warning_system.alert(
            active_thresholds,
            timestamp=timestamp
        )

    def _update_state_machine(self, angle_values, timestamp):
        """Update repetition phases and return any resulting event."""
        return self.exercise.update_state_machine(
            angle_values,
            timestamp=timestamp
        )

    def _handle_rep_start(self, event):
        """Start scoring when the state machine detects a new repetition."""
        if event is not None and event["type"] == "start":
            self.start_rep(
                event["rep_number"],
                event["start_time"]
            )
    def _handle_danger(self, danger_thresholds, timestamp):
        """Terminate the current set following a DANGER condition."""
        self.warning_system.alert([], timestamp=timestamp)
        summary = self.finish_set(timestamp=timestamp, reason="danger_abort")

        return {
            "status": "danger",
            "danger_thresholds": danger_thresholds,
            "set_summary": summary,
        }

    def _record_rep_sample(self, angle_values, timestamp):
        """Record the current frame if a repetition is being scored."""
        if not self.form_scorer.is_active:
            return

        self.form_scorer.update_sample(
            angle_values,
            self.exercise.get_scoring_states(),
            timestamp
        )

    def _handle_rep_end(self, event):
        """Score completed repetitions or discard incomplete scoring state."""
        if event is None:
            return None

        if event["type"] == "complete":
            return self.finish_rep(event["rep"])

        if event["type"] == "incomplete":
            # The state machine has already retained the incomplete attempt.
            # Do not add it to the completed-repetition accumulator.
            self.form_scorer.reset()
            return None

        if event["type"] == "start":
            return None

        raise ValueError(
            f"Unknown repetition event: {event['type']}"
        )

    def _abort_active_rep(self, timestamp, reason):
        """Record an active attempt as incomplete and release scoring state."""
        incomplete_event = None

        if self.exercise.current_state != "idle":
            incomplete_event = self.exercise.abort_rep(
                timestamp,
                reason
            )

        if self.form_scorer.is_active:
            self.form_scorer.reset()

        return incomplete_event

    def finish_set(self, timestamp=None, reason="manual_set_end"):
        """End a set, handle an active attempt and store its summary."""
        if self.set_accumulator is None:
            return None

        current_time = (time.monotonic() if timestamp is None else timestamp)

        # An unfinished repetition is retained by the state machine but
        # excluded from completed-repetition scoring statistics.
        self._abort_active_rep(current_time, reason)

        summary = build_set_summary(
            self.set_accumulator.get_statistics()
        )

        self.__sets_by_exercise[self.exercise.id].append(summary)

        # Discard set-specific infrastructure.
        self.form_scorer = None
        self.set_accumulator = None
        self.analyser.reset()

        return summary

    def finish_exercise(self):
        """Finish the current set and discard exercise infrastructure."""
        if self.exercise is None:
            return None

        summary = self.finish_set(reason="exercise_finished")

        self.exercise = None
        self.analyser = None

        return summary

    def process_frame(self, rgb_frame, timestamp=None):
        """Process one camera frame through the complete RackForm pipeline."""
        self.__require_active_set()
        sample_time = (time.monotonic() if timestamp is None else timestamp)
        angle_values = self._analyse_frame(rgb_frame,sample_time)
        active_thresholds = self._update_thresholds(angle_values,sample_time)
        
        danger_thresholds = self._get_danger_thresholds(active_thresholds)
        if danger_thresholds:
            return self._handle_danger(danger_thresholds, sample_time)
        
        triggered_alert = self._update_warnings(active_thresholds,sample_time)
        rep_event = self._update_state_machine(angle_values,sample_time)
        self._handle_rep_start(rep_event)
        self._record_rep_sample(angle_values,sample_time)
        rep_result = self._handle_rep_end(rep_event)
        return {
            "status": "running",
            "timestamp": sample_time,
            "angle_values": angle_values,
            "active_thresholds": active_thresholds,
            "triggered_alert": triggered_alert,
            "current_alert": self.warning_system.current_alert,
            "rep_event": rep_event,
            "rep_result": rep_result,
        }
