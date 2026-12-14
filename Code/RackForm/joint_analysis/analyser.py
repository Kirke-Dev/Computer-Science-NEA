import time

from .analysis_math import calculate_angle
from .one_euro import OneEuroFilter
from settings import (
    ONE_EURO_BETA,
    ONE_EURO_D_CUTOFF_HZ,
    ONE_EURO_MIN_CUTOFF_HZ,
)


class Analyser:
    """Run pose estimation and return filtered exercise joint angles."""

    def __init__(
        self,
        model,
        exercise,
        filter_beta=ONE_EURO_BETA,
        filter_min_cutoff=ONE_EURO_MIN_CUTOFF_HZ,
        filter_d_cutoff=ONE_EURO_D_CUTOFF_HZ
    ):
        self.__model = model
        self.__angles = exercise.angles
        self.__results = None
        self.__stored_angles = {
            angle.name: angle.get_start_value()
            for angle in self.__angles
        }
        self.__filters = [
            OneEuroFilter(
                beta=filter_beta,
                min_cutoff_freq=filter_min_cutoff,
                d_cutoff_freq=filter_d_cutoff
            )
            for angle in self.__angles
        ]

    def get_results(self):
        """Return the most recent MediaPipe pose results."""
        return self.__results

    def get_stored_angles(self):
        """Return the last calculated angle values."""
        return self.__stored_angles.copy()

    def update_results(self, rgb_frame):
        """Run pose estimation on an RGB frame."""
        self.__results = self.__model.process(rgb_frame)

    def get_angle_values(self, timestamp=None):
        """Calculate filtered 3D angles from MediaPipe world landmarks.

        Normalised image landmarks are used only for visibility checks. A
        missing or low-confidence measurement returns None rather than a
        potentially misleading angle.
        """
        image_landmarks = getattr(self.__results, "pose_landmarks", None)
        world_landmarks = getattr(
            self.__results,
            "pose_world_landmarks",
            None
        )
        sample_time = time.monotonic() if timestamp is None else timestamp

        for index, angle in enumerate(self.__angles):
            filtered_value = None

            if (
                image_landmarks is not None
                and world_landmarks is not None
                and angle.is_visible(image_landmarks)
            ):
                landmarks = world_landmarks.landmark
                landmark_indices = angle.get_landmarks()

                try:
                    raw_value = calculate_angle(
                        landmarks[landmark_indices[0]],
                        landmarks[landmark_indices[1]],
                        landmarks[landmark_indices[2]]
                    )
                except IndexError:
                    raw_value = None

                if raw_value is not None:
                    filtered_value = self.__filters[index].smooth(
                        raw_value,
                        sample_time
                    )
            # If a measurement is missing, return None but retain the filters internal history.

            self.__stored_angles[angle.name] = filtered_value

        return self.__stored_angles.copy()

    def reset(self):
        """resets the filters and results of the analyser for a new set"""
        self.__results = None
        self.__stored_angles = {angle.name: None for angle in self.__angles}
        for fil in self.__filters:
            fil.reset()

