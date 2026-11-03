import numpy as np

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
            
