class Warning_System():
    def __init__(self, alert_values, alert_patterns):
        self.current_alert = None

    def prioritise(self, thresholds):
        '''takes as input a 2D array of thresholds and decides which one is the most severe'''