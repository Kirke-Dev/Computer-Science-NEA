import math
import time


class Threshold:
    """Evaluate a form threshold with optional hysteresis and dwell time."""

    def __init__(
        self,
        name,
        angle_name,
        value,
        type_of,
        message,
        severity,
        personalisation,
        hysteresis=0.0,
        trigger_delay=0.0
    ):
        if type_of not in ("min", "max"):
            raise ValueError("Threshold type must be 'min' or 'max'")

        self.__value = float(value)
        self.__hysteresis = float(hysteresis)
        self.__trigger_delay = float(trigger_delay)
        if not math.isfinite(self.__value):
            raise ValueError("Threshold value must be finite")
        if not math.isfinite(self.__hysteresis) or self.__hysteresis < 0:
            raise ValueError("Hysteresis must be finite and non-negative")
        if not math.isfinite(self.__trigger_delay) or self.__trigger_delay < 0:
            raise ValueError("Trigger delay must be finite and non-negative")

        self.__name = name
        self.__type = type_of
        self.__severity = severity
        self.__angle_name = angle_name
        self.__message = message
        self.personalisation_vals = personalisation
        self.__pending_since = None
        self.__is_active = False

    def get_value(self):
        return self.__value

    def get_type(self):
        return self.__type

    def get_severity(self):
        return self.__severity

    def get_message(self):
        return self.__message

    def get_angle_val(self, angle_dict):
        """Return this threshold's angle, or None when it is unavailable."""
        return angle_dict.get(self.__angle_name)

    def exceeded(self, angle_val):
        """Return the raw threshold comparison without changing its state."""
        if angle_val is None:
            return False
        if self.__type == "min":
            return angle_val < self.__value
        return angle_val > self.__value

    def __cleared(self, angle_val):
        """Check whether the angle crossed the hysteresis reset limit."""
        if self.__type == "min":
            return angle_val >= self.__value + self.__hysteresis
        return angle_val <= self.__value - self.__hysteresis

    def reset(self):
        """Clear pending and active state after an unavailable measurement."""
        self.__pending_since = None
        self.__is_active = False

    def update(self, angle_val, timestamp=None):
        """Update this threshold and return whether its warning is active.

        A violation must persist for ``trigger_delay`` seconds before it is
        activated. Once active, hysteresis prevents small movements around the
        threshold from repeatedly switching the warning on and off.
        """
        if angle_val is None:
            self.reset()
            return False

        try:
            angle_val = float(angle_val)
        except (TypeError, ValueError):
            self.reset()
            return False

        if not math.isfinite(angle_val):
            self.reset()
            return False

        current_time = (
            time.monotonic() if timestamp is None else float(timestamp)
        )
        if not math.isfinite(current_time):
            raise ValueError("Threshold timestamp must be finite")

        if self.__is_active:
            if self.__cleared(angle_val):
                self.__is_active = False
            return self.__is_active

        if not self.exceeded(angle_val):
            self.__pending_since = None
            return False

        if self.__pending_since is None:
            self.__pending_since = current_time

        elif current_time < self.__pending_since:
            # A reset clock must not count towards the dwell period.
            self.__pending_since = current_time

        if current_time - self.__pending_since >= self.__trigger_delay:
            self.__is_active = True
            self.__pending_since = None

        return self.__is_active
