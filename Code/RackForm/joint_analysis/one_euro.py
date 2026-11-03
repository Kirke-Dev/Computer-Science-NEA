import math

def smoothing_factor(cutoff_freq, sampling_period):
    '''Calculate and return the smoothing factor'''
    time_const = 1/(2*math.pi*cutoff_freq)
    return 1/(1+(time_const/sampling_period))

def exp_smoothing(smoothing_factor, x, x_prev):
    '''Return a smoothed value for x'''
    return (smoothing_factor*x) + ((1-smoothing_factor)*x_prev)

class OneEuroFilter():
    '''A class to store the values required for the One Euro Filter, then calculate it based off these stored values
    angle0: the initial value for the angle this is being called on
    beta: configurable value that determines how quickly the filter responds to fast movement - determines how strongly the speed changes the cutoff freq.
    min_cutoff_freq: configurable value that serves as a baseline for smoothing - lower value means smoother, but potentially more lag.
    d_angle0: the rate of change of the angle - this should be 0
    fps: the rate of speed of capture
    d_cutoff_freq: the cutoff frequency for calculating the change in speed.'''
    def __init__(self, angle0, beta = 0.0, min_cutoff_freq = 1.0, d_angle0 = 0.0, fps = 30, d_cutoff_freq = 1.0):
        # user parameters
        self.cutoff_freq = float(min_cutoff_freq)
        self.beta = float(beta)
        self.d_cutoff_freq = float(d_cutoff_freq)
        self.sampling_period = float(1/fps)
        # previous values 
        self.prev_angle = float(angle0)
        self.prev_d_angle = float(d_angle0)
        self.prev_deriv_angle = float(d_angle0)

    def smooth(self, angle):

        # calculate a filtered rate of change of the angle - i.e. how fast the raw angle input is changing
        a = smoothing_factor(self.d_cutoff_freq, self.sampling_period)
        d_angle = (angle - self.prev_angle) / self.sampling_period
        smooth_d_angle = exp_smoothing(a, d_angle, self.prev_deriv_angle)

        # now calculate the value of the angle based on this
        cutoff_freq = self.cutoff_freq + self.beta * abs(smooth_d_angle)
        a = smoothing_factor(cutoff_freq, self.sampling_period)
        angle_estimate = exp_smoothing(a, angle, self.prev_angle)

        # save the new values
        self.prev_angle = angle_estimate
        self.prev_d_angle = smooth_d_angle
        self.prev_deriv_angle = smooth_d_angle

        return angle_estimate
    

