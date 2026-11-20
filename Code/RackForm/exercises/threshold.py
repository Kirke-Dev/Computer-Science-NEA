
import math
import time

from settings import MAX_SAMPLE_GAP_SECONDS


class Threshold:
    """Monitor a continuous form condition with hysteresis and dwell time."""

    def __init__(
        self,
        name,
        angle_name,
        value,
        type_of,
        message,
        severity,
        hysteresis=0.0,
        trigger_delay=0.0,
        score_weight=1.0
    ):
        if type_of not in ("min", "max"):
            raise ValueError("Threshold type must be 'min' or 'max'")

        self.__value = self.__finite_number(value, "Threshold value")
        self.__hysteresis = self.__finite_number(
            hysteresis, "Hysteresis"
        )
        self.__trigger_delay = self.__finite_number(
            trigger_delay, "Trigger delay"
        )
        self.__score_weight = self.__finite_number(
            score_weight, "Score weight"
        )

        if self.__hysteresis < 0:
            raise ValueError("Hysteresis must be non-negative")
        if self.__trigger_delay < 0:
            raise ValueError("Trigger delay must be non-negative")
        if self.__score_weight < 0:
            raise ValueError("Score weight must be non-negative")

        self.__name = name
        self.__type = type_of
        self.__severity = severity
        self.__angle_name = angle_name
        self.__message = message

        self.__pending_since = None
        self.__active_since = None
        self.__is_active = False
        self.__is_available = False

        # Timestamp of the most recent valid angle measurement.
        self.__last_available_time = None

    @staticmethod
    def __finite_number(value, label):
        """Convert a value to a finite float or raise a clear error."""
        try:
            number = float(value)
        except (TypeError, ValueError) as error:
            raise ValueError(f"{label} must be a number") from error

        if not math.isfinite(number):
            raise ValueError(f"{label} must be finite")

        return number

    def get_name(self):
        return self.__name

    def get_angle_name(self):
        return self.__angle_name

    def get_value(self):
        return self.__value

    def get_type(self):
        return self.__type

    def get_severity(self):
        return self.__severity

    def get_message(self):
        return self.__message

    def get_score_weight(self):
        return self.__score_weight

    def get_angle_val(self, angle_dict):
        """Return this threshold's angle, or None when it is unavailable."""
        return angle_dict.get(self.__angle_name)

    def get_scoring_state(self):
        """Return the timing and activation state used by FormScorer."""
        return {
            "available": self.__is_available,
            "active": self.__is_active,
            "pending_since": self.__pending_since,
            "active_since": self.__active_since,
        }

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
        """Clear pending and active state after a prolonged dropout."""
        self.__pending_since = None
        self.__active_since = None
        self.__is_active = False
        self.__is_available = False
        self.__last_available_time = None

    def update(self, angle_val, timestamp=None):
        """Update this threshold and return whether its warning is active.

        Brief measurement dropouts preserve the existing threshold state.
        Dropouts exceeding the shared maximum sample gap reset it.

        The trigger delay continues through a short dropout, but the
        violation tracker remains responsible for excluding unobserved
        time from the form score.
        """
        current_time = (
            time.monotonic()
            if timestamp is None
            else self.__finite_number(timestamp, "Threshold timestamp")
        )

        # Prevent a backwards timestamp from corrupting the dwell timer.
        if (
            self.__last_available_time is not None
            and current_time < self.__last_available_time
        ):
            self.reset()

        # Validate the incoming angle.
        try:
            angle_val = float(angle_val)
        except (TypeError, ValueError):
            angle_val = None

        if angle_val is not None and not math.isfinite(angle_val):
            angle_val = None

        # Handle an unavailable angle measurement.
        if angle_val is None:
            self.__is_available = False

            # Preserve state only while the gap remains within the same
            # limit used by MeasurementTracker and FormScorer.
            if (
                self.__last_available_time is None
                or current_time - self.__last_available_time
                > MAX_SAMPLE_GAP_SECONDS
            ):
                self.reset()

            # Keep an already-active warning alive through a brief dropout.
            # The scoring tracker still sees available=False and excludes
            # the unobserved interval from the form penalty.
            return self.__is_active

        # A valid measurement has resumed.
        #
        # If the gap was too long, discard the old threshold state before
        # processing this measurement as a fresh observation.
        if (
            self.__last_available_time is not None
            and current_time - self.__last_available_time
            > MAX_SAMPLE_GAP_SECONDS
        ):
            self.reset()

        self.__is_available = True
        self.__last_available_time = current_time

        # Maintain an already-active violation using hysteresis.
        if self.__is_active:
            if self.__cleared(angle_val):
                self.__is_active = False
                self.__active_since = None

            return self.__is_active

        # The threshold is not currently active.
        if not self.exceeded(angle_val):
            self.__pending_since = None
            self.__active_since = None
            return False

        # Start the pending trigger timer.
        if self.__pending_since is None:
            self.__pending_since = current_time

        elif current_time < self.__pending_since:
            # A reset clock must not count towards the dwell period.
            self.__pending_since = current_time

        elapsed = current_time - self.__pending_since

        # Activate once the condition has persisted for long enough.
        if (
            elapsed >= self.__trigger_delay
            or math.isclose(
                elapsed,
                self.__trigger_delay,
                rel_tol=1e-9,
                abs_tol=1e-9
            )
        ):
            self.__active_since = self.__pending_since
            self.__pending_since = None
            self.__is_active = True

        return self.__is_active
