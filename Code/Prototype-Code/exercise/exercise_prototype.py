import numpy as np
import pandas as pd

"""this prototype is to validate the use of JSON for storing exercise configurations"""


class Exercise:
    def __init__(self, filename):
        exercise = pd.read_json(filename)
