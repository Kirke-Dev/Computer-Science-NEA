from settings import MIN_LANDMARK_VISIBILITY


class Angle:
    """Store the landmarks and visibility requirement for a joint angle."""

    def __init__(
        self, name, start_value, landmarks,
        min_visibility=MIN_LANDMARK_VISIBILITY
    ):
        if not 0.0 <= min_visibility <= 1.0:
            raise ValueError("min_visibility must be between 0 and 1")

        self.name = name
        self.__start_value = start_value
        self.__landmarks = landmarks
        self.min_visibility = float(min_visibility)

    def get_landmarks(self):
        return self.__landmarks

    def get_start_value(self):
        return self.__start_value

    def is_visible(self, results):
        """Check that every required image landmark is visible enough."""
        if results is None:
            return False
        try:
            return all(
                float(results.landmark[index].visibility)
                >= self.min_visibility
                for index in self.__landmarks
            )
        except (AttributeError, IndexError, TypeError, ValueError):
            return False
