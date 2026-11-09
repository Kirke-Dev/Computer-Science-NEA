import time
class RepStateMachine:
    """Track exercise phases and record completed repetitions."""

    def __init__(self, start_phase, min_rep_duration, states):
        if start_phase not in ("concentric", "eccentric"):
            raise ValueError(
                "start_phase must be either 'concentric' or 'eccentric'"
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
        self.state_entry_time = time.monotonic()
        self.rep_start_time = time.monotonic()
        self.last_rep_valid = True

    def __next_state(self):
        """Return the next state in the repetition sequence."""
        return self.state_transitions[self.current_state]

    @staticmethod
    def __parse_guard(guard):
        """Parse one guard into its angle name, operator and limit."""
        parts = guard.split()
        if len(parts) != 3:
            raise ValueError(f"Invalid guard: {guard!r}")

        angle_name, operator, raw_limit = parts
        if operator not in ("<", ">"):
            raise ValueError(f"Unsupported guard operator: {operator}")

        return {
            "angle": angle_name,
            "operator": operator,
            "value": float(raw_limit),
        }

    def __get_guard_groups(self, state_name):
        """Return parsed guard groups for a state.

        Conditions in one group use AND logic. Separate groups use OR logic.
        The older ``guards`` format is retained as separate OR alternatives.
        """
        state_config = self.states[state_name]

        if "guard_groups" in state_config and "guards" in state_config:
            raise ValueError(
                f"State '{state_name}' cannot define both 'guards' "
                "and 'guard_groups'"
            )

        if "guard_groups" in state_config:
            raw_groups = state_config["guard_groups"]
        elif "guards" in state_config:
            raw_groups = [[guard] for guard in state_config["guards"]]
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

    def __guard_is_met(self, guard, angle_value):
        """Check one guard against an available angle value."""
        if guard["operator"] == ">":
            return angle_value > guard["value"]
        return angle_value < guard["value"]

    def __enter_state(self, new_state):
        """Update the state and record a repetition when returning to idle."""
        now = time.monotonic()
        if new_state == "idle" and self.current_state != "idle":
            rep_duration = now - self.rep_start_time
            rep = {
                "rep_number": len(self.reps) + 1,
                "duration": rep_duration,
                "valid": rep_duration >= self.min_rep_duration,
            }
            self.reps.append(rep)
            self.last_rep_valid = rep["valid"]

        if new_state != "idle" and self.current_state == "idle":
            self.rep_start_time = now

        self.current_state = new_state
        self.state_entry_time = now

    def update(self, angles: dict) -> None:
        """Advance when a complete, available guard group is satisfied.

        A group requires every condition in that group to be true. A group
        containing a ``None`` measurement cannot be evaluated. Another fully
        available group can still trigger the transition.
        """
        candidate_state = self.__next_state()
        guard_groups = self.__get_guard_groups(candidate_state)

        # Missing keys indicate a configuration error, not an invisible joint.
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
                self.__enter_state(candidate_state)
                return