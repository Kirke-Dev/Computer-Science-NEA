import time

from .angle import Angle
from .endpoint import Endpoint
from .state_machine import RepStateMachine
from .threshold import Threshold
from settings import MIN_LANDMARK_VISIBILITY


class Exercise:
    """Define an exercise's angles, repetition logic and form criteria."""

    def __init__(
        self,
        name,
        ex_id,
        angles,
        state_machine,
        thresholds,
        endpoints=None
    ):
        self.name = name
        self.id = ex_id
        self.state_machine = RepStateMachine(
            state_machine.get("start_phase"),
            state_machine.get("min_rep_duration"),
            state_machine.get("states"),
            state_machine.get("guard_hysteresis_degrees", 5.0),
            state_machine.get("phase_timeout_seconds", 0),
        )
        self.angles = [
            Angle(
                angle_name,
                values.get("start_value"),
                values.get("landmarks"),
                values.get("min_visibility", MIN_LANDMARK_VISIBILITY)
            )
            for angle_name, values in angles.items()
        ]
        self.thresholds = [
            Threshold(
                threshold_name,
                values.get("angle_name"),
                values.get("value"),
                values.get("type"),
                values.get("message"),
                values.get("severity"),
                values.get("hysteresis", 0.0),
                values.get("trigger_delay", 0.0),
                values.get("score_weight", 1.0)
            )
            for threshold_name, values in thresholds.items()
        ]
        endpoint_definitions = endpoints or {}
        self.endpoints = [
            Endpoint(
                endpoint_name,
                values.get("angle_name"),
                values.get("measurement"),
                values.get("target"),
                values.get("target_type"),
                values.get("message"),
                values.get("score_weight", 1.0),
                values.get("score_tolerance")
            )
            for endpoint_name, values in endpoint_definitions.items()
        ]
        if len(self.endpoints) == 0:
            self.endpoints = None

        # Catch misspelled angle references 
        angle_names = {angle.name for angle in self.angles}
        self.state_machine.validate_angle_names(angle_names)
        for criterion in self.thresholds + self.endpoints:
            if criterion.get_angle_name() not in angle_names:
                raise ValueError(
                    f"Criterion '{criterion.get_name()}' refers "
                    f"to unknown angle '{criterion.get_angle_name()}'"
                )

    def check_thresholds(self, angle_values, timestamp=None):
        """Return thresholds active at this sample time."""
        current_time = time.monotonic() if timestamp is None else timestamp
        return [
            threshold
            for threshold in self.thresholds
            if threshold.update(
                threshold.get_angle_val(angle_values),
                current_time
            )
        ]

    def get_scoring_states(self):
        """Return threshold timing and activation states for form scoring."""
        return {
            threshold.get_name(): threshold.get_scoring_state()
            for threshold in self.thresholds
        }

    @property
    def current_state(self):
        return self.state_machine.current_state

    @property
    def rep_count(self):
        return self.state_machine.rep_count

    @property
    def attempt_count(self):
        return self.state_machine.attempt_count

    def update_state_machine(self, angle_values, timestamp=None):
        """Update the state machine and return any repetition event."""
        return self.state_machine.update(angle_values, timestamp)

    def reset_for_set(self):
        """Reset repetition and threshold state for a new set."""
        self.state_machine.reset()

        for threshold in self.thresholds:
            threshold.reset()


    def abort_rep(self, timestamp=None, reason="manual_set_end"):
        """Abort the active repetition and retain it as incomplete."""
        return self.state_machine.abort(timestamp, reason)