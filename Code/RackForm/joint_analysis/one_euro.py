
    
  
import math
import time


def smoothing_factor(cutoff_freq, sampling_period):
    """Calculate the One Euro filter smoothing factor."""
    if cutoff_freq <= 0 or sampling_period <= 0:
        raise ValueError(
            "Cutoff frequency and sampling period must be positive"
        )

    time_constant = 1 / (2 * math.pi * cutoff_freq)
    return 1 / (1 + time_constant / sampling_period)


def exp_smoothing(alpha, value, previous_value):
    """Return an exponentially smoothed value."""
    return alpha * value + (1 - alpha) * previous_value


class OneEuroFilter:
    """Adaptively smooth an angle using the actual time between samples."""

    def __init__(
        self,
        beta=0.02,
        min_cutoff_freq=1.0,
        d_cutoff_freq=1.0
    ):
        if beta < 0:
            raise ValueError("beta cannot be negative")
        if min_cutoff_freq <= 0 or d_cutoff_freq <= 0:
            raise ValueError("Cutoff frequencies must be positive")

        self.min_cutoff_freq = float(min_cutoff_freq)
        self.beta = float(beta)
        self.d_cutoff_freq = float(d_cutoff_freq)
        self.reset()

    def reset(self):
        """Clear filter history after an unavailable measurement."""
        self.previous_raw = None
        self.previous_filtered = None
        self.previous_derivative = 0.0
        self.previous_timestamp = None

    def smooth(self, angle, timestamp=None):
        """Filter an angle using the measured interval between samples."""
        angle = float(angle)
        if not math.isfinite(angle):
            self.reset()
            return None

        if timestamp is None:
            timestamp = time.monotonic()

        # Use the first valid measurement as the initial filter value.
        if self.previous_timestamp is None:
            self.previous_raw = angle
            self.previous_filtered = angle
            self.previous_derivative = 0.0
            self.previous_timestamp = timestamp
            return angle

        sampling_period = timestamp - self.previous_timestamp
        if sampling_period <= 0:
            sampling_period = 1e-6

        # Filter the derivative before using it to adjust the cutoff frequency.
        derivative = (angle - self.previous_raw) / sampling_period
        derivative_alpha = smoothing_factor(
            self.d_cutoff_freq,
            sampling_period
        )
        filtered_derivative = exp_smoothing(
            derivative_alpha,
            derivative,
            self.previous_derivative
        )

        cutoff_freq = (
            self.min_cutoff_freq
            + self.beta * abs(filtered_derivative)
        )
        angle_alpha = smoothing_factor(cutoff_freq, sampling_period)
        filtered_angle = exp_smoothing(
            angle_alpha,
            angle,
            self.previous_filtered
        )

        self.previous_raw = angle
        self.previous_filtered = filtered_angle
        self.previous_derivative = filtered_derivative
        self.previous_timestamp = timestamp

        return filtered_angle

