"""Coordinate threshold and endpoint scoring for exercise repetitions."""

import math

from .criterion_config import build_criteria
from .criterion_scorer import calculate_rep_score, score_criterion
from .coverage_calculator import (
    calculate_overall_coverage,
    is_criterion_scoreable,
)
from .feedback.feedback_generator import build_feedback
from .measurement_tracker import (
    create_rep_state,
    parse_angle,
    update_measurement,
)
from .feedback.set_summary import build_set_summary
from .violation_tracker import close_violation, update_violation
from settings import (
    MAX_SAMPLE_GAP_SECONDS,
    MINIMUM_CRITERION_COVERAGE,
    MINIMUM_CRITERION_SAMPLES,
    MINIMUM_SCORED_CRITERION_COVERAGE,
)


class FormScorer:
    """Collect form measurements and score repetitions and exercise sets.

    Thresholds are monitored throughout each repetition. Endpoints are
    assessed at repetition completion using the minimum or maximum angle
    recorded for their configured joint.
    """

    def __init__(
        self,
        thresholds,
        minimum_coverage=MINIMUM_SCORED_CRITERION_COVERAGE,
        minimum_criterion_coverage=MINIMUM_CRITERION_COVERAGE,
        minimum_samples=MINIMUM_CRITERION_SAMPLES,
        endpoints=None
    ):
        self.minimum_scored_criterion_coverage = self.__fraction(
            minimum_coverage, "Minimum scored-criterion coverage"
        )
        self.minimum_coverage = self.minimum_scored_criterion_coverage
        self.minimum_criterion_coverage = self.__fraction(
            minimum_criterion_coverage,
            "Minimum criterion coverage"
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
        self.repetitions = []

    @staticmethod
    def __fraction(value, label):
        try:
            number = float(value)
        except (TypeError, ValueError) as error:
            raise ValueError(f"{label} must be a number") from error
        if not math.isfinite(number) or not 0 <= number <= 1:
            raise ValueError(f"{label} must be between 0 and 1")
        return number

    @property
    def max_sample_gap(self):
        """Return the shared measurement-gap limit used by Threshold."""
        return MAX_SAMPLE_GAP_SECONDS

    def start_rep(self, rep_number, timestamp):
        """Begin collecting measurements for a repetition."""
        if self.active_rep is not None:
            raise RuntimeError("A repetition is already being scored")

        current_time = float(timestamp)
        if not math.isfinite(current_time):
            raise ValueError("Scoring timestamp must be finite")

        self.active_rep = create_rep_state(
            rep_number,
            current_time,
            self.criteria
        )

    def update_sample(self, angle_values, threshold_states, timestamp):
        """Record angles and current continuous-threshold states."""
        if self.active_rep is None:
            return
        if not isinstance(angle_values, dict):
            raise TypeError("Angle values must be supplied as a dictionary")
        if not isinstance(threshold_states, dict):
            raise TypeError(
                "Threshold states must be supplied as a dictionary"
            )

        current_time = float(timestamp)
        if not math.isfinite(current_time):
            raise ValueError("Scoring timestamp must be finite")
        if current_time < self.active_rep["start_time"]:
            raise ValueError("Sample timestamp precedes repetition start")

        previous_time = self.active_rep["last_timestamp"]
        if previous_time is not None and current_time < previous_time:
            raise ValueError("Scoring timestamps must not go backwards")
        if previous_time == current_time:
            return

        rep_start = self.active_rep["start_time"]
        criterion_stats = self.active_rep["criterion_stats"]

        for criterion in self.criteria:
            if criterion["weight"] <= 0:
                continue

            name = criterion["name"]
            angle = parse_angle(angle_values.get(criterion["angle_name"]))
            stats = criterion_stats[name]
            (
                available,
                valid_interval,
                previous_available_timestamp
            ) = update_measurement(
                stats,
                angle,
                current_time,
                self.max_sample_gap
            )

            if criterion["kind"] == "threshold":
                update_violation(
                    stats,
                    threshold_states.get(name, {}),
                    available,
                    current_time,
                    valid_interval,
                    previous_available_timestamp,
                    rep_start
                )

        self.active_rep["last_timestamp"] = current_time

    def finish_rep(self, rep):
        """Calculate and store the score for a completed repetition."""
        if self.active_rep is None:
            raise RuntimeError("No repetition is currently being scored")
        if rep["rep_number"] != self.active_rep["rep_number"]:
            raise ValueError(
                "Completed repetition does not match active score"
            )

        rep_duration = float(rep["duration"])
        rep_start = float(rep["start_time"])
        rep_end = float(rep["end_time"])
        if not math.isfinite(rep_duration) or rep_duration <= 0:
            raise ValueError("Repetition duration must be finite and positive")
        if not math.isfinite(rep_start) or not math.isfinite(rep_end):
            raise ValueError("Repetition times must be finite")
        if rep_end <= rep_start or not math.isclose(
            rep_end - rep_start,
            rep_duration,
            rel_tol=1e-6,
            abs_tol=1e-6
        ):
            raise ValueError("Repetition start, end and duration do not match")
        if not math.isclose(
            rep_start,
            self.active_rep["start_time"],
            rel_tol=0.0,
            abs_tol=1e-6
        ):
            raise ValueError("Completed repetition start does not match")

        last_timestamp = self.active_rep["last_timestamp"]
        if last_timestamp is not None and last_timestamp > rep_end:
            raise ValueError("A scoring sample occurs after repetition end")

        criterion_stats = self.active_rep["criterion_stats"]
        for criterion in self.criteria:
            if (
                criterion["kind"] == "threshold"
                and criterion["weight"] > 0
            ):
                stats = criterion_stats[criterion["name"]]
                if stats["violation_start"] is not None:
                    close_violation(
                        stats,
                        stats["last_available_timestamp"],
                        rep_start
                    )

        overall_coverage, criterion_coverages = calculate_overall_coverage(
            self.criteria,
            criterion_stats,
            rep_duration
        )

        criterion_results = {}
        for criterion in self.criteria:
            if criterion["weight"] <= 0:
                continue

            name = criterion["name"]
            stats = criterion_stats[name]
            coverage = criterion_coverages[name]
            scoreable = is_criterion_scoreable(
                stats,
                coverage,
                self.minimum_criterion_coverage,
                self.minimum_samples
            )
            criterion_results[name] = score_criterion(
                criterion,
                stats,
                coverage,
                rep_start,
                scoreable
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

        if score is None:
            assessment_status = "insufficient"
        elif scored_criterion_coverage < 100:
            assessment_status = "partial"
        else:
            assessment_status = "complete"

        scored_criteria = [
            name for name, result in criterion_results.items()
            if result["score"] is not None
        ]
        unavailable_criteria = [
            name for name, result in criterion_results.items()
            if result["score"] is None
        ]
        feedback = build_feedback(criterion_results, scored_weight)

        result = {
            "rep_number": rep["rep_number"],
            "duration": rep_duration,
            "valid": rep["valid"],
            "score": score,
            "coverage": overall_coverage,
            "scored_criterion_coverage": scored_criterion_coverage,
            "assessment_status": assessment_status,
            "scored_criteria": scored_criteria,
            "unavailable_criteria": unavailable_criteria,
            "criteria": criterion_results,
            "feedback": feedback,
        }

        self.repetitions.append(result)
        self.active_rep = None
        return result

    def get_set_summary(self):
        """Return the scores and coverage accumulated for the current set."""
        return build_set_summary(self.repetitions)

    def reset(self):
        """Clear the active repetition and all completed repetition scores."""
        self.active_rep = None
        self.repetitions = []