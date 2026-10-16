from analysis_math import calculate_angle
from one_euro import OneEuroFilter
class Analyser():
    '''Take as input the exercise and model. returns the processed angles. Analyses the angles to check for form faults'''
    def __init__(self, model, exercise):
        self.model = model
        self.exercise = exercise
        self.angles = self.exercise.angles
        self.results = []
        self.stored_angles = {angle.name : angle.get_start_value() for angle in self.angles}
        # an array of filters, with each one corresponding to the angle in the same index in angles()
        self.filters = (OneEuroFilter(angle.get_start_value()) for angle in self.angles)

    def update_results(self, rgb_frame):
            """update results variable to the current results from the model"""
            self.results = self.model.process(rgb_frame)

    def get_angle_values(self):
        """Update the dictionary of angles and their smoothed values."""
        for angle, i in enumerate(self.angles):
            landmarks = angle.get_landmarks()
            if angle.is_visible():
                raw_value = calculate_angle(
                    self.results.landmark[landmarks[0]],
                    self.results.landmark[landmarks[1]],
                    self.results.landmark[landmarks[2]],
                )
                smooth_value = self.filters[i].smooth(raw_value)
            self.stored_angles[angle.name] = smooth_value

    def check_thresholds(self):
        for threshold in self.exercise.thresholds:
             pass    

    
        

