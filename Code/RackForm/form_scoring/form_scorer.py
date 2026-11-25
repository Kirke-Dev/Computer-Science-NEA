import math
from number_validation import fraction
from .criterion_config import build_criteria
from .criterion_scorer import calculate_rep_score, score_criterion
from .coverage_calculator import (
    calculate_criterion_coverage,
    is_criterion_scoreable,
)
from .measurement_tracker import create_rep_state, update_measurement
from .violation_tracker import update_violation
from settings import (
    MAX_SAMPLE_GAP_SECONDS,
    MINIMUM_CRITERION_COVERAGE,
    MINIMUM_CRITERION_SAMPLES,
    MINIMUM_SCORED_CRITERION_COVERAGE,
)


class FormScorer:
    """Score thresholds over time and endpoints from rep extremes"""

    def __init__(
        self,
        thresholds,
        minimum_coverage=MINIMUM_SCORED_CRITERION_COVERAGE,
        minimum_criterion_coverage=MINIMUM_CRITERION_COVERAGE,
        minimum_samples=MINIMUM_CRITERION_SAMPLES,
        endpoints=None,
    ):
        self.minimum_scored_criterion_coverage = fraction(
            minimum_coverage,
            "Minimum scored-criterion coverage",
        )
        self.minimum_coverage = self.minimum_scored_criterion_coverage
        self.minimum_criterion_coverage = fraction(
            minimum_criterion_coverage,
            "Minimum criterion coverage",
        )

        if (
            not isinstance(minimum_samples, int)
            or isinstance(minimum_samples, bool)
            or minimum_samples < 1
        ):
            raise ValueError("Minimum samples must be a positive integer")

        self.minimum_samples = minimum_samples
        self.criteria = build_criteria(thresholds, endpoints or ())
        self.total_weight = sum(
            criterion["weight"]
            for criterion in self.criteria
            if criterion["weight"] > 0
        )
        self.active_rep = None

    @property
    def max_sample_gap(self):
        """Return the same maximum interval used by Threshold."""
        return MAX_SAMPLE_GAP_SECONDS

    @property
    def is_active(self):
        """Whether a repetition is currently being scored."""
        return self.active_rep is not None

    def start_rep(self, rep_number, timestamp):
        """Begin collecting measurements for one repetition."""
        if self.active_rep is not None:
            raise RuntimeError("A repetition is already being scored")

        current_time = self.__timestamp(timestamp, "Scoring timestamp")
        self.active_rep = create_rep_state(
            rep_number,
            current_time,
            self.criteria,
        )

    def update_sample(self, angle_values, threshold_states, timestamp):
        """Record all required angles through the shared measurement adapter."""
        if self.active_rep is None:
            return

        if not isinstance(angle_values, dict):
            raise TypeError("Angle values must be supplied as a dictionary")
        if not isinstance(threshold_states, dict):
            raise TypeError("Threshold states must be supplied as a dictionary")

        current_time = self.__timestamp(timestamp, "Scoring timestamp")
        if current_time < self.active_rep["start_time"]:
            raise ValueError("Sample timestamp precedes repetition start")

        previous_time = self.active_rep["last_timestamp"]
        if previous_time is not None and current_time < previous_time:
            raise ValueError("Scoring timestamps must not go backwards")
        if previous_time == current_time:
            return

        criterion_stats = self.active_rep["criterion_stats"]

        for criterion in self.criteria:
            if criterion["weight"] <= 0:
                continue

            name = criterion["name"]
            stats = criterion_stats[name]
            angle = angle_values.get(criterion["angle_name"])

            available, valid_interval = update_measurement(
                stats,
                angle,
                current_time,
                self.max_sample_gap,
            )

            if criterion["kind"] == "threshold":
                update_violation(
                    stats,
                    threshold_states.get(name, {}),
                    available,
                    current_time,
                    valid_interval,
                    self.active_rep["start_time"],
                )

        self.active_rep["last_timestamp"] = current_time

    def get_current_score(self, timestamp):
        """Return a provisional score for the active repetition, if scoreable."""
        if self.active_rep is None:
            return None

        current_time = self.__timestamp(timestamp, "Scoring timestamp")
        duration = current_time - self.active_rep["start_time"]
        if duration <= 0:
            return None

        return self.__calculate_result(duration, valid=True)["score"]

    def finish_rep(self, rep):
        """Calculate a completed or incomplete attempt's compact score result."""
        if self.active_rep is None:
            raise RuntimeError("No repetition is currently being scored")
        if not isinstance(rep, dict):
            raise TypeError("Completed repetition must be a dictionary")
        if rep.get("rep_number") != self.active_rep["rep_number"]:
            raise ValueError("Completed repetition does not match active score")

        rep_duration = self.__timestamp(
            rep.get("duration"),
            "Repetition duration",
        )
        rep_start = self.__timestamp(
            rep.get("start_time"),
            "Repetition start time",
        )
        rep_end = self.__timestamp(
            rep.get("end_time"),
            "Repetition end time",
        )

        if rep_duration <= 0:
            raise ValueError("Repetition duration must be positive")
        if rep_end <= rep_start or not math.isclose(
            rep_end - rep_start,
            rep_duration,
            rel_tol=1e-6,
            abs_tol=1e-6,
        ):
            raise ValueError("Repetition start, end and duration do not match")
        if not math.isclose(
            rep_start,
            self.active_rep["start_time"],
            rel_tol=0.0,
            abs_tol=1e-6,
        ):
            raise ValueError("Completed repetition start does not match")

        last_timestamp = self.active_rep["last_timestamp"]
        if last_timestamp is not None and last_timestamp > rep_end:
            raise ValueError("A scoring sample occurs after repetition end")

        valid = rep.get("valid")
        if not isinstance(valid, bool):
            raise ValueError("Completed repetition must contain a boolean valid flag")

        result = self.__calculate_result(rep_duration, valid)
        self.active_rep = None
        return result

    def __calculate_result(self, rep_duration, valid):
        """Score the current measurement snapshot without modifying it."""
        criterion_stats = self.active_rep["criterion_stats"]
        criterion_results = {}

        for criterion in self.criteria:
            if criterion["weight"] <= 0:
                continue

            name = criterion["name"]
            stats = criterion_stats[name]
            coverage = calculate_criterion_coverage(stats, rep_duration)
            scoreable = is_criterion_scoreable(
                stats,
                coverage,
                self.minimum_criterion_coverage,
                self.minimum_samples,
            )
            criterion_results[name] = score_criterion(
                criterion,
                stats,
                scoreable,
            )

        score, scored_weight = calculate_rep_score(criterion_results)
        scored_criterion_coverage = (
            scored_weight / self.total_weight * 100
            if self.total_weight > 0 else 0.0
        )

        if (
            scored_criterion_coverage
            < self.minimum_scored_criterion_coverage * 100
        ):
            score = None

        return {
            "valid": valid,
            "score": score,
            "criteria": criterion_results,
        }

    def reset(self):
        """Discard any active repetition's temporary measurement state."""
        self.active_rep = None

    @staticmethod
    def __timestamp(value, label):
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError(f"{label} must be numeric") from error

        if not math.isfinite(number):
            raise ValueError(f"{label} must be finite")
        return number
