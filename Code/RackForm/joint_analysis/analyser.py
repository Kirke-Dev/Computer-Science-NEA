import time

from .analysis_math import calculate_angle
from .one_euro import OneEuroFilter


class Analyser:
    """Run pose estimation and return filtered exercise joint angles."""

    def __init__(
        self,
        model,
        angles,
        frame_width=640,
        frame_height=480,
        filter_beta=0.02,
        filter_min_cutoff=1.0,
        filter_d_cutoff=1.0
    ):
        if frame_width <= 0 or frame_height <= 0:
            raise ValueError("Frame dimensions must be positive")

        self.__model = model
        self.__angles = angles
        self.__results = None
        self.__frame_width = int(frame_width)
        self.__frame_height = int(frame_height)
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
        """Process a frame and update the image dimensions when available."""
        if rgb_frame is not None:
            frame_shape = getattr(rgb_frame, "shape", None)
            if frame_shape is None or len(frame_shape) < 2:
                raise ValueError("rgb_frame must be an image with a shape")

            frame_height, frame_width = frame_shape[:2]
            if frame_width <= 0 or frame_height <= 0:
                raise ValueError("Frame dimensions must be positive")

            self.__frame_width = int(frame_width)
            self.__frame_height = int(frame_height)

        self.__results = self.__model.process(rgb_frame)

    def get_angle_values(self):
        """Calculate filtered 3D angles.

        Return None for unavailable or invalid measurements.
        """
        pose_landmarks = getattr(self.__results, "pose_landmarks", None)
        sample_time = time.monotonic()

        for index, angle in enumerate(self.__angles):
            filtered_value = None

            if pose_landmarks and angle.is_visible(pose_landmarks):
                landmarks = pose_landmarks.landmark
                landmark_indices = angle.get_landmarks()
                raw_value = calculate_angle(
                    landmarks[landmark_indices[0]],
                    landmarks[landmark_indices[1]],
                    landmarks[landmark_indices[2]],
                    self.__frame_width,
                    self.__frame_height
                )

                if raw_value is not None:
                    filtered_value = self.__filters[index].smooth(
                        raw_value,
                        sample_time
                    )
                else:
                    self.__filters[index].reset()
            else:
                # Do not carry stale filter values through missing landmarks.
                self.__filters[index].reset()

            self.__stored_angles[angle.name] = filtered_value

        return self.__stored_angles.copy()
