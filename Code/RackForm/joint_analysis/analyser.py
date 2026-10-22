from .analysis_math import calculate_angle
from .one_euro import OneEuroFilter
class Analyser():
    '''Take as input the exercise and model. returns the processed angles. Analyses the angles to check for form faults'''
    def __init__(self, model, exercise):
        self.__model = model
        self.__exercise = exercise
        self.__angles = exercise.angles
        self.__results = []
        self.__stored_angles = {angle.name : angle.get_start_value() for angle in self.__angles}
        # an array of filters, with each one corresponding to the angle in the same index in angles()
        self.__filters = (OneEuroFilter(angle.get_start_value()) for angle in self.__angles)

    def get_results(self):
         return self.__results
    
    def update_results(self, rgb_frame):
            """update results variable to the current results from the model"""
            self.__results = self.__model.process(rgb_frame)

    def get_angle_values(self):
        """Update the dictionary of angles and their smoothed values."""
        for angle, i in enumerate(self.__angles):
            landmarks = angle.get_landmarks()
            smooth_value = None
            if angle.is_visible():
                raw_value = calculate_angle(
                    self.__results.landmark[landmarks[0]],
                    self.__results.landmark[landmarks[1]],
                    self.__results.landmark[landmarks[2]],
                )
                smooth_value = self.__filters[i].smooth(raw_value)
            self.__stored_angles[angle.name] = smooth_value

    def check_thresholds(self):
        '''checks each threshold to see if it has been exceeded. returns a 2D array of exceeded thresholds in the form [[severity, message],[severity, message]...+]'''
        exceeded_thresholds = []
        for threshold in self.__exercise.thresholds:
             value = threshold.get_angle_val(self.__stored_angles)
             if threshold.exceeded(value):
                  exceeded_thresholds.append([threshold.get_severity(), threshold.get_message()])
        return exceeded_thresholds
                      

    
        

