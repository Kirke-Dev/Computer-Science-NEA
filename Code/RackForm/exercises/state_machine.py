import time

class RepStateMachine:
    def __init__(self, start_phase, min_rep_duration, states):
        self.start_phase = start_phase
        self.states = states
        transitions = (['concentric', 'lockout', 'eccentric'] if self.start_phase == 'concentric' else ['eccentric', 'lockout', 'concentric'])
        sequence = ['idle'] + transitions + ['idle']
        self.state_transitions = dict(zip(sequence, sequence[1:]))
        self.min_rep_duration = min_rep_duration
        self.current_state = 'idle'
        self.reps = []
        self.state_entry_time = time.monotonic()
        self.rep_start_time = time.monotonic()
        self.last_rep_valid = True

    def __next_state(self):
        '''returns the next state'''
        return self.state_transitions[self.current_state]

    def __get_guard_angles(self, guards: list):
        '''get the names and values of the angles required for the guard
        returns a list of dictionaries containing angle name, operator, value.'''
        parsed_guards = []
        for guard in guards:
            angle_name, operator, value = guard.split()
            parsed_guards.append({
                "angle": angle_name,
                "operator": operator,
                "value": float(value),
            })
        return parsed_guards

    def __enter_state(self, new_state):
        '''Update current state, stamp entry time, and count reps on return to idle.'''
        now = time.monotonic()
        if new_state == 'idle' and self.current_state != 'idle':
            rep_duration = now - self.rep_start_time
            rep = {
                "rep_number": len(self.reps) + 1,
                "duration": rep_duration,
                "valid": rep_duration >= self.min_rep_duration,
            }
            self.reps.append(rep)
            self.last_rep_valid = rep["valid"]
        if new_state != 'idle' and self.current_state == 'idle':
            self.rep_start_time = now
        self.current_state = new_state
        self.state_entry_time = now

    def update(self, angles: dict) -> None:
        '''takes as input a dictionary of the specific angles needed for the set of guards. checks if the angle thresholds have been exceeded for the next state, and if so, transition to it'''
        candidate_state = self.__next_state()
        guards = self.states[candidate_state]["guards"]
        parsed_guards = self.__get_guard_angles(guards)

        # validate every guard's angle is present before evaluating - raises KeyError naming the missing angle
        for guard in parsed_guards:
            if guard["angle"] not in angles:
                raise KeyError(f"angle '{guard['angle']}' required by '{candidate_state}' state not found in provided angles")
            # if any angles have not been reliably seen, skip measurements for this frame
            if angles[guard["angle"]] is None:
                return

        # now perform an 'or' check to see if any of the guards are exceeded
        exceeded = False
        for guard in parsed_guards:
            if not exceeded:
                if guard["operator"] == ">":
                    exceeded = angles[guard["angle"]] > guard["value"]
                elif guard["operator"] == "<":
                    exceeded = angles[guard["angle"]] < guard["value"]
                if exceeded:
                    self.__enter_state(candidate_state)