import json
import math
import numpy as np
class RepStateMachine:
    def __init__(self, start_phase, start_buffer, min_rep_duration, states, timeouts):
        self.start_phase = start_phase
        self.states = states
        self.start_buffer = start_buffer
        self.min_rep_duration = min_rep_duration
        self.timeouts = timeouts

class Angle:
    def __init__(self, name, start_value, landmarks, min_visibility = 0.5):
        self.name = name
        self.__start_value = start_value
        self.__landmarks = landmarks
        self.min_visibility = min_visibility

    def get_landmarks(self):
        return self.__landmarks

    def get_start_value(self):
        return self.__start_value

    def is_visible(self, results):
        '''Function returns true when all landmarks have a confidence score of 0.5 or higher'''
        return results and np.array([
            results.landmark[landmark].visibility > self.min_visibility for landmark in self.__landmarks
                                    ]).all()
            

class Threshold:
    """NEED TO DEAL WITH MESSAGE MIN MAX ISSUE"""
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
        self.state_machine = RepStateMachine(state_machine["start_phase"], state_machine["min_rep_duration"], state_machine["states"], state_machine["timeouts"])
        angle_names = list(angles)
        self.angles = []
        for name in angle_names:
            values = angles['name']
            self.angles.append(Angle(name, values['start_value'], values['landmarks']))
        threshold_names = list(thresholds)
        self.thresholds = []
        for name in threshold_names:
            values = thresholds[name]
            self.thresholds.append(Threshold(values['angle_name'], values['min'], values['max'], values['message'], values['severity'], values['personalised']))