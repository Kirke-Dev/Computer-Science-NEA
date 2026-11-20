import math


class Endpoint:
    """Store the target position and scoring rules for one rep endpoint."""

    def __init__(
        self,
        name,
        angle_name,
        measurement,
        target,
        target_type,
        message,
        score_weight=1.0,
        score_tolerance=None
    ):
        if measurement not in ("min", "max"):
            raise ValueError("Endpoint measurement must be 'min' or 'max'")
        if target_type not in ("min", "max"):
            raise ValueError("Endpoint target_type must be 'min' or 'max'")

        self.__target = self.__finite_number(target, "Endpoint target")
        self.__score_weight = self.__finite_number(
            score_weight, "Endpoint score weight"
        )
        if self.__score_weight < 0:
            raise ValueError("Endpoint score weight must be non-negative")

        if score_tolerance is None:
            self.__score_tolerance = None
        else:
            self.__score_tolerance = self.__finite_number(
                score_tolerance, "Endpoint score tolerance"
            )
            if self.__score_tolerance <= 0:
                raise ValueError("Endpoint score tolerance must be positive")

        if self.__score_weight > 0 and self.__score_tolerance is None:
            raise ValueError(
                "A scoreable endpoint requires a positive score_tolerance"
            )

        self.__name = name
        self.__angle_name = angle_name
        self.__measurement = measurement
        self.__target_type = target_type
        self.__message = message

    @staticmethod
    def __finite_number(value, label):
        """Convert a value to a finite float or raise a error."""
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

    def get_measurement(self):
        return self.__measurement

    def get_target(self):
        return self.__target

    def get_target_type(self):
        return self.__target_type

    def get_message(self):
        return self.__message

    def get_score_weight(self):
        return self.__score_weight

    def get_score_tolerance(self):
        return self.__score_tolerance

    def get_angle_val(self, angle_dict):
        """Return this endpoint's angle, or None when it is unavailable."""
        return angle_dict.get(self.__angle_name)