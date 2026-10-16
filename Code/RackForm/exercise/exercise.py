import json
import math

class RepStateMachine:
    def __init__(self, start_phase, start_threshold, start_buffer, min_rep_duration, states, timeouts):
        self.start_phase = start_phase
        self.states = states
        self.start_threshold = start_threshold
        self.start_buffer = start_buffer
        self.min_rep_duration = min_rep_duration
        self.timeouts = timeouts

class Angle:
    def __init__(self, name, landmarks):
        self.name = name
        self.__landmarks == landmarks

class Threshold:
    def __init__(self, angle_name, minimum, maximum, message, severity, personalisation):
        self.name = angle_name
        self.min = minimum
        self.max = maximum
        self.severity = severity
        self.message = message
        self.personalisation_vals = personalisation


class Exercise:
    '''Defines a general template for each exercise to adopt'''
    def __init__(self, name, ex_id, state_machine, angles, thresholds):
        self.name = name
        self.id = ex_id
        self.state_machine = RepStateMachine(state_machine["start_phase"], state_machine["start_threshold"], state_machine["start_buffer"], state_machine["min_rep_duration"], state_machine["states"], state_machine["timeouts"])
        self.angles = angles
        threshold_names = list(thresholds)
        self.thresholds = []
        for name in threshold_names:
            values = thresholds[name]
            self.thresholds.append(Threshold(values['angle_name'], values['min'], values['max'], values['message'], values['severity'], values['personalised']))