import math
import time


class RepStateMachine:
    """Track exercise phases and record completed repetitions."""

    def __init__(self, start_phase, min_rep_duration, states):
        if start_phase not in ("concentric", "eccentric"):
            raise ValueError(
                "start_phase must be either 'concentric' or 'eccentric'"
            )

        try:
            min_rep_duration = float(min_rep_duration)
        except (TypeError, ValueError) as error:
            raise ValueError("Minimum rep duration must be a number") from error
        if not math.isfinite(min_rep_duration) or min_rep_duration <= 0:
            raise ValueError(
                "Minimum rep duration must be finite and positive"
            )

        self.start_phase = start_phase
        self.states = states
        phases = (
            ["concentric", "lockout", "eccentric"]
            if start_phase == "concentric"
            else ["eccentric", "lockout", "concentric"]
        )
        sequence = ["idle"] + phases + ["idle"]
        self.state_transitions = dict(zip(sequence, sequence[1:]))
        self.min_rep_duration = min_rep_duration
        self.current_state = "idle"
        self.reps = []
        self.state_entry_time = None
        self.rep_start_time = None
        self.last_timestamp = None
        self.last_rep_valid = True

    def __next_state(self):
        """Return the next state in the repetition sequence."""
        return self.state_transitions[self.current_state]

    def validate_angle_names(self, angle_names):
        """Validate every state guard against the exercise's angle names."""
        available_angles = set(angle_names)

        for state_name in self.state_transitions.values():
            for group in self.__get_guard_groups(state_name):
                for guard in group:
                    if guard["angle"] not in available_angles:
                        raise ValueError(
                            f"State '{state_name}' refers to unknown angle "
                            f"'{guard['angle']}'"
                        )

    @staticmethod
    def __parse_guard(guard):
        """Parse one guard into its angle name, operator and limit."""
        parts = guard.split()
        if len(parts) != 3:
            raise ValueError(f"Invalid guard: {guard!r}")

        angle_name, operator, raw_limit = parts
        if operator not in ("<", ">"):
            raise ValueError(f"Unsupported guard operator: {operator}")

        try:
            value = float(raw_limit)
        except ValueError as error:
            raise ValueError(f"Invalid guard limit: {raw_limit!r}") from error
        if not math.isfinite(value):
            raise ValueError("Guard limits must be finite")

        return {
            "angle": angle_name,
            "operator": operator,
            "value": value,
        }

    def __get_guard_groups(self, state_name):
        """Return parsed guard groups for a state.

        Conditions in one group use AND logic. Separate groups use OR logic.
        """
        state_config = self.states[state_name]

        if "guard_groups" in state_config:
            raw_groups = state_config["guard_groups"]
        else:
            raise KeyError(
                f"State '{state_name}' must define 'guard_groups'"
            )

        if not isinstance(raw_groups, list) or not raw_groups:
            raise ValueError(
                f"State '{state_name}' must contain at least one guard group"
            )

        parsed_groups = []
        for group in raw_groups:
            if not isinstance(group, list) or not group:
                raise ValueError(
                    f"Every guard group in '{state_name}' must be a "
                    "non-empty list"
                )
            parsed_groups.append(
                [self.__parse_guard(guard) for guard in group]
            )

        return parsed_groups

    @staticmethod
    def __guard_is_met(guard, angle_value):
        """Check one guard against an available angle value."""
        if guard["operator"] == ">":
            return angle_value > guard["value"]
        return angle_value < guard["value"]

    def __enter_state(self, new_state, timestamp):
        """Change phase and return a repetition start or completion event."""
        previous_state = self.current_state
        event = None

        if previous_state == "idle" and new_state != "idle":
            self.rep_start_time = timestamp
            event = {
                "type": "start",
                "rep_number": len(self.reps) + 1,
                "start_time": timestamp,
            }

        elif previous_state != "idle" and new_state == "idle":
            if self.rep_start_time is None:
                raise RuntimeError("Cannot complete a rep without a start time")

            rep_duration = timestamp - self.rep_start_time
            rep = {
                "rep_number": len(self.reps) + 1,
                "start_time": self.rep_start_time,
                "end_time": timestamp,
                "duration": rep_duration,
                "valid": (
                    rep_duration >= self.min_rep_duration
                    or math.isclose(
                        rep_duration,
                        self.min_rep_duration,
                        rel_tol=1e-9,
                        abs_tol=1e-9
                    )
                ),
            }
            self.reps.append(rep)
            self.last_rep_valid = rep["valid"]
            self.rep_start_time = None
            event = {
                "type": "complete",
                "rep": rep.copy(),
            }

        self.current_state = new_state
        self.state_entry_time = timestamp
        return event

    def update(self, angles: dict, timestamp=None):
        """Advance the phase when a complete guard group is satisfied.

        Return a start event when a repetition begins, a completion event when
        it ends, or None when the current sample does not change the phase.
        """
        current_time = (
            time.monotonic() if timestamp is None else float(timestamp)
        )
        if not math.isfinite(current_time):
            raise ValueError("State-machine timestamp must be finite")
        if (
            self.last_timestamp is not None
            and current_time < self.last_timestamp
        ):
            raise ValueError("State-machine timestamps must not go backwards")
        if self.last_timestamp == current_time:
            return None
        self.last_timestamp = current_time

        candidate_state = self.__next_state()
        guard_groups = self.__get_guard_groups(candidate_state)

        # Missing keys indicate a configuration error.
        for group in guard_groups:
            for guard in group:
                if guard["angle"] not in angles:
                    raise KeyError(
                        f"angle '{guard['angle']}' required by "
                        f"'{candidate_state}' state not found in provided "
                        "angles"
                    )

        for group in guard_groups:
            group_values = [angles[guard["angle"]] for guard in group]

            # A group is unavailable if any of its measurements are missing.
            if any(value is None for value in group_values):
                continue

            # All conditions in this group must pass before it can trigger.
            if all(
                self.__guard_is_met(guard, value)
                for guard, value in zip(group, group_values)
            ):
                return self.__enter_state(candidate_state, current_time)

        return None