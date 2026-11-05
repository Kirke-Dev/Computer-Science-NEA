from .analysis_math import calculate_angle
from .one_euro import OneEuroFilter
class Analyser():
    '''Take as input the angles in the current exercise class and model. returns the processed angles. Analyses the angles to check for form faults'''
    def __init__(self, model, angles):
        self.__model = model
        self.__angles = angles
        self.__results = None
        self.__stored_angles = {angle.name : angle.get_start_value() for angle in self.__angles}
        # an array of filters, with each one corresponding to the angle in the same index in angles()
        self.__filters = [OneEuroFilter(angle.get_start_value()) for angle in self.__angles]

    def get_results(self):
         return self.__results
    
    def get_stored_angles(self):
         return self.__stored_angles
    
    def update_results(self, rgb_frame):
            """update results variable to the current results from the model"""
            self.__results = self.__model.process(rgb_frame)

    def get_angle_values(self):
        """Calculate and return the current smoothed angle values."""
        pose_landmarks = self.__results.pose_landmarks
        for i, angle in enumerate(self.__angles):
            smooth_value = None
            if angle.is_visible(pose_landmarks):
                landmarks = pose_landmarks.landmark
                indices = angle.get_landmarks()
                raw_value = calculate_angle(
                    landmarks[indices[0]],
                    landmarks[indices[1]],
                    landmarks[indices[2]]
                )
                smooth_value = self.__filters[i].smooth(raw_value)
            self.__stored_angles[angle.name] = smooth_value
        return self.__stored_angles.copy()
                      

    
        

