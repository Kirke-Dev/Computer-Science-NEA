import mediapipe as mp
import numpy as np
from analysis_math import calculate_angles
from one_euro import OneEuroFilter
import math

class Analyser():
    '''Take as input the landmarks and the model, and return the processed angles'''
    def __init__(self, landmarks, model, exercise):
        self.landmarks = landmarks
        self.model = model
        self.exercise = exercise



    def get_results(self, rgb_frame):
        """Returns the results made from the selected model"""
        return self.model.process(rgb_frame)

    
        

