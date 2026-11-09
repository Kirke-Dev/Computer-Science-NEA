import time

from .angle import Angle
from .state_machine import RepStateMachine
from .threshold import Threshold


class Exercise:
    """Define an exercise's joint angles, rep counting and form thresholds."""

    def __init__(self, name, ex_id, angles, state_machine, thresholds):
        self.name = name
        self.id = ex_id
        self.state_machine = RepStateMachine(
            state_machine["start_phase"],
            state_machine["min_rep_duration"],
            state_machine["states"]
        )
        self.angles = [
            Angle(
                angle_name,
                values["start_value"],
                values["landmarks"],
                values.get("min_visibility", 0.75)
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
                values.get("personalised"),
                values.get("hysteresis", 0.0),
                values.get("trigger_delay", 0.0)
            )
            for threshold_name, values in thresholds.items()
        ]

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

    @property
    def current_state(self):
        return self.state_machine.current_state

    @property
    def rep_count(self):
        return len(self.state_machine.reps)

    def update_state_machine(self, angle_values):
        """Update the state machine using the latest measured angles."""
        self.state_machine.update(angle_values)
