import json
import math
import numpy as np
class RepStateMachine:
    def __init__(self, start_phase, min_rep_duration, states, timeouts):
        self.start_phase = start_phase
        self.states = states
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
    def __init__(self, name, angle_name, value, type, message, severity, personalisation):
        self.__name = name
        self.__value = value
        self.__type = type
        self.__severity = severity
        self.__angle_name = angle_name
        self.__message = message
        self.personalisation_vals = personalisation

    def get_value(self):
        return self.__value

    def get_type(self):
        return self.__type
    
    def get_severity(self):
        return self.__severity

    def get_message(self):
        return self.__message

    def get_angle_val(self, angle_dict):
        '''Returns the value of the angle in this threshold. returns none if the angle is not found'''
        try:
            return angle_dict[self.angle_name]
        except KeyError:
            return

    def exceeded(self, angle_val):
        '''checks if threshold is exceeded. returns True if so'''
        if self.__type == 'min':
            return angle_val > self.__value
        elif self.__type == 'max':
            return angle_val < self.__value
    

class Exercise:
    '''Defines a general template for each exercise to adopt'''
    def __init__(self, name, ex_id, state_machine, angles, thresholds):
        self.name = name
        self.id = ex_id
        self.state_machine = RepStateMachine(state_machine["start_phase"], state_machine["min_rep_duration"], state_machine["states"], state_machine["timeouts"])
        angle_names = list(angles)
        self.angles = []
        for name in angle_names:
            values = angles[name]
            self.angles.append(Angle(name, values['start_value'], values['landmarks']))
        threshold_names = list(thresholds)
        self.thresholds = []
        for name in threshold_names:
            values = thresholds[name]
            self.thresholds.append(Threshold(name, values['angle_name'], values['value'], values['type'], values['message'], values['severity'], values['personalised']))