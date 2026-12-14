import math
import time
from number_validation import number, positive_number, non_negative_number
class RepStateMachine:
    """Track exercise phases, apply guard hysteresis and record rep attempts."""

    def __init__(
        self,
        start_phase,
        min_rep_duration,
        states,
        guard_hysteresis_degrees=5.0,
        phase_timeout_seconds=0,
    ):
        if start_phase not in ("concentric", "eccentric"):
            raise ValueError(
                "start_phase must be either 'concentric' or 'eccentric'"
            )
        if not isinstance(states, dict):
            raise TypeError("State definitions must be a dictionary")

        self.min_rep_duration = positive_number(
            min_rep_duration,
            "Minimum rep duration",
        )
        self.guard_hysteresis_degrees = non_negative_number(
            guard_hysteresis_degrees,
            "Guard hysteresis",
        )
        # 0 is the default value, meaning no phase timeouts
        if phase_timeout_seconds == 0:
            self.phase_timeout_seconds = None
        else:
            self.phase_timeout_seconds = positive_number(
                phase_timeout_seconds,
                "Phase timeout",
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

        # Parse guards once at construction rather than reparsing JSON strings
        # on every camera frame.
        required_states = set(self.state_transitions.values())
        missing_states = required_states.difference(states)
        if missing_states:
            raise KeyError(
                "Missing state definitions: "
                + ", ".join(sorted(missing_states))
            )
        self._guard_groups = {
            state_name: self.__parse_guard_groups(state_name)
            for state_name in required_states
        }

        self.current_state = "idle"
        self.reps = []
        self.state_entry_time = None
        self.rep_start_time = None
        self.last_timestamp = None


    @property
    def rep_count(self):
        """Number of completed repetitions, excluding failed attempts."""
        return sum(rep["completed"] for rep in self.reps)

    @property
    def attempt_count(self):
        """Number of completed and incomplete recorded attempts."""
        return len(self.reps)

    def __next_state(self):
        return self.state_transitions[self.current_state]

    def validate_angle_names(self, angle_names):
        """Validate every configured guard against the exercise's angles."""
        available_angles = set(angle_names)
        for state_name, groups in self._guard_groups.items():
            for group in groups:
                for guard in group:
                    if guard["angle"] not in available_angles:
                        raise ValueError(
                            f"State '{state_name}' refers to unknown angle "
                            f"'{guard['angle']}'"
                        )

    @staticmethod
    def __parse_guard(guard):
        parts = guard.split()
        if len(parts) != 3:
            raise ValueError(f"Invalid guard: {guard!r}")

        angle_name, operator, raw_limit = parts
        if operator not in ("<", ">"):
            raise ValueError(f"Unsupported guard operator: {operator}")

        try:
            value = float(raw_limit)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError(f"Invalid guard limit: {raw_limit!r}") from error
        if not math.isfinite(value):
            raise ValueError("Guard limits must be finite")

        return {"angle": angle_name, "operator": operator, "value": value}

    def __parse_guard_groups(self, state_name):
        """Parse AND groups with OR alternatives for a transition state."""
        state_config = self.states[state_name]
        if "guard_groups" not in state_config:
            raise KeyError(
                f"State '{state_name}' must define 'guard_groups'"
            )

        raw_groups = state_config["guard_groups"]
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

    def __guard_is_met(self, guard, angle_value):
        """Require the angle to clear the configured hysteresis margin."""
        limit = guard["value"]
        margin = self.guard_hysteresis_degrees
        if guard["operator"] == ">":
            return angle_value > limit + margin
        return angle_value < limit - margin

    def __enter_state(self, new_state, timestamp):
        """"""
        previous_state = self.current_state
        event = None

        if previous_state == "idle" and new_state != "idle":
            self.rep_start_time = timestamp
            event = {
                "type": "start",
                "rep_number": self.attempt_count + 1,
                "start_time": timestamp,
            }

        elif previous_state != "idle" and new_state == "idle":
            if self.rep_start_time is None:
                raise RuntimeError("Cannot complete a rep without a start time")

            rep_duration = timestamp - self.rep_start_time
            rep = {
                "rep_number": self.attempt_count + 1,
                "start_time": self.rep_start_time,
                "end_time": timestamp,
                "duration": rep_duration,
                "completed": True,
                "valid": (
                    rep_duration >= self.min_rep_duration
                    or math.isclose(
                        rep_duration,
                        self.min_rep_duration,
                        rel_tol=1e-9,
                        abs_tol=1e-9,
                    )
                ),
                "end_reason": "completed",
            }
            self.reps.append(rep)
            self.rep_start_time = None
            event = {"type": "complete", "rep": rep.copy()}

        self.current_state = new_state
        self.state_entry_time = timestamp
        return event

    def __record_incomplete(self, timestamp, reason):
        """Record an interrupted attempt and return the machine to idle."""
        if self.current_state == "idle" or self.rep_start_time is None:
            self.current_state = "idle"
            self.state_entry_time = timestamp
            return None

        rep = {
            "rep_number": self.attempt_count + 1,
            "start_time": self.rep_start_time,
            "end_time": timestamp,
            "duration": max(0.0, timestamp - self.rep_start_time),
            "completed": False,
            "valid": False,
            "end_reason": reason,
        }
        if reason == "phase_timeout":
            rep["timed_out_state"] = self.current_state

        self.reps.append(rep)
        self.rep_start_time = None
        self.current_state = "idle"
        self.state_entry_time = timestamp
        return {"type": "incomplete", "rep": rep.copy()}

    def abort(self, timestamp=None, reason="manual_set_end"):
        """End an active attempt early, retaining it as incomplete."""
        current_time = self.__timestamp(timestamp)
        self.__check_timestamp_order(current_time)
        self.last_timestamp = current_time
        return self.__record_incomplete(current_time, reason)

    def reset(self):
        """Reset all repetition state ready for a new set."""
        self.current_state = "idle"
        self.reps.clear()
        self.state_entry_time = None
        self.rep_start_time = None
        self.last_timestamp = None

    def update(self, angles: dict, timestamp=None):
        """Advance one phase, recording completed or timed-out repetitions."""
        if not isinstance(angles, dict):
            raise TypeError("Angles must be supplied as a dictionary")

        current_time = self.__timestamp(timestamp)
        self.__check_timestamp_order(current_time)
        if self.last_timestamp == current_time:
            return None
        self.last_timestamp = current_time

        candidate_state = self.__next_state()
        guard_groups = self._guard_groups[candidate_state]

        for group in guard_groups:
            for guard in group:
                if guard["angle"] not in angles:
                    raise KeyError(
                        f"angle '{guard['angle']}' required by "
                        f"'{candidate_state}' state not found in provided "
                        "angles"
                    )

        for group in guard_groups:
            values = [angles[guard["angle"]] for guard in group]
            if any(value is None for value in values):
                continue
            if all(
                self.__guard_is_met(guard, value)
                for guard, value in zip(group, values)
            ):
                return self.__enter_state(candidate_state, current_time)


        if (
            self.current_state != "idle"
            and self.state_entry_time is not None
            and self.phase_timeout_seconds is not None
            and current_time - self.state_entry_time
            >= self.phase_timeout_seconds
        ):
            return self.__record_incomplete(current_time, "phase_timeout")

        return None

    def __timestamp(self, timestamp):
        current_time = time.monotonic() if timestamp is None else timestamp
        return number(current_time, "State-machine timestamp")

    def __check_timestamp_order(self, current_time):
        if self.last_timestamp is not None and current_time < self.last_timestamp:
            raise ValueError("State-machine timestamps must not go backwards")
