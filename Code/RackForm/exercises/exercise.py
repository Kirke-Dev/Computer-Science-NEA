from state_machine import RepStateMachine
from threshold import Threshold
from angle import Angle

class Exercise:
    '''Defines a general template for each exercise to adopt'''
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