from pyparsing import Each

from .threshold import Threshold
from .angle import Angle
from .state_machine import *

class Exercise:
    """Defines a general template for each exercise to adopt
    deals with all the Rep Counting, State Evalutation and Threshold Evaluation"""
    def __init__(self, name, ex_id, angles, state_machine, thresholds):
        self.name = name
        self.id = ex_id
        self.state_machine = RepStateMachine(state_machine["start_phase"], state_machine["min_rep_duration"], state_machine["states"])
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

    def check_thresholds(self, angle_values):
        """Takes the current smoothed value dictionary from the Analyser as input. Checks each threshold to see if it has been exceeded. returns an array of the exceeded thresholds"""
        exceeded_thresholds = []
        for threshold in self.thresholds:
             value = threshold.get_angle_val(angle_values)
             if value is not None and threshold.exceeded(value):
                  exceeded_thresholds.append(threshold)
        return exceeded_thresholds

    @property
    def current_state(self):
        return self.state_machine.current_state

    @property
    def rep_count(self):
        return len(self.state_machine.reps)

    def update_state_machine(self, angle_values):
        '''Given the stored angles from the Analyser Updates the State Machine to count the reps and track states'''
        self.state_machine.update(angle_values)
    


                      