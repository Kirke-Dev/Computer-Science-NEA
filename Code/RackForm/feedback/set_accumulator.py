import math


class SetFeedbackAccumulator:
    """Maintain running set statistics and recurring form issues.

    Each completed repetition is consumed immediately. Only aggregate counts,
    sums and one entry per distinct feedback message are retained. Summary
    calculations are deliberately handled by the separate set_summary module.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        """Clear all statistics ready for a new set."""
        self.completed_reps = 0
        self.valid_reps = 0
        self.scored_reps = 0
        self.partially_assessed_reps = 0
        self.insufficient_reps = 0
        self.total_score = 0.0
        self.issue_statistics = {}

    def add_repetition(self, rep_result):
        """Consume one compact FormScorer result into the running totals."""
        if not isinstance(rep_result, dict):
            raise TypeError("Repetition result must be a dictionary")

        valid = rep_result.get("valid")
        if not isinstance(valid, bool):
            raise ValueError("Repetition result must contain a boolean 'valid'")

        rep_score = self._validated_score(
            rep_result.get("score"), "Repetition score"
        )
        criterion_results = rep_result.get("criteria")
        if not isinstance(criterion_results, dict):
            raise TypeError("Repetition criteria must be a dictionary")

        # Validate and normalise everything before changing the accumulator.
        # This prevents a malformed criterion from leaving half a rep stored.
        normalised_criteria = []
        scored_weight = 0.0

        for name, result in criterion_results.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Criterion names must be non-empty strings")
            if not isinstance(result, dict):
                raise TypeError("Each criterion result must be a dictionary")

            score = self._validated_score(
                result.get("score"), "Criterion score"
            )
            weight = self._validated_weight(result.get("weight"))
            message = result.get("message") or (
                "Review this part of the movement."
            )
            if not isinstance(message, str):
                raise TypeError("Criterion feedback message must be text")

            normalised_criteria.append((name, score, weight, message))

            if score is not None and weight > 0:
                scored_weight += weight

        if rep_score is not None and scored_weight <= 0:
            raise ValueError(
                "A scored repetition must contain at least one scored criterion"
            )

        # Update repetition-level totals after all validation has succeeded.
        self.completed_reps += 1

        if valid:
            self.valid_reps += 1

        if rep_score is not None:
            self.scored_reps += 1
            self.total_score += rep_score

        has_scored_criterion = scored_weight > 0
        has_unscored_criterion = any(
            score is None and weight > 0
            for _, score, weight, _ in normalised_criteria
        )

        if not has_scored_criterion:
            self.insufficient_reps += 1

        elif has_unscored_criterion or rep_score is None:
            self.partially_assessed_reps += 1

        # Group identical user-facing messages within this repetition.
        # A rep counts once for issue frequency, while all matching criteria
        # contribute to the issue's overall score impact.
        repetition_issues = {}

        for name, score, weight, message in normalised_criteria:
            if score is None or weight <= 0:
                continue

            issue = repetition_issues.setdefault(
                message,
                {"affected": False, "score_impact": 0.0}
            )

            if score < 100.0 - 1e-9:
                issue["affected"] = True

            issue["score_impact"] += (
                weight * (100.0 - score) / scored_weight
            )

        # A message is assessed when at least one criterion producing it
        # received a score during this repetition.
        for message, issue in repetition_issues.items():
            stats = self.issue_statistics.setdefault(
                message,
                {
                    "assessed_reps": 0,
                    "affected_reps": 0,
                    "total_score_impact": 0.0,
                }
            )

            stats["assessed_reps"] += 1

            if issue["affected"]:
                stats["affected_reps"] += 1

            stats["total_score_impact"] += issue["score_impact"]

    def get_statistics(self):
        """Return a detached snapshot of the accumulated set statistics.
        Contains running totals and aggregate issue data.
        """
        return {
            "completed_reps": self.completed_reps,
            "valid_reps": self.valid_reps,
            "scored_reps": self.scored_reps,
            "partially_assessed_reps": self.partially_assessed_reps,
            "insufficient_reps": self.insufficient_reps,
            "total_score": self.total_score,
            "issues": {
                message: stats.copy()
                for message, stats in self.issue_statistics.items()
            },
        }

    @staticmethod
    def _validated_score(value, label):
        if value is None:
            return None

        if isinstance(value, bool):
            raise ValueError(f"{label} must be numeric or None")

        try:
            score = float(value)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError(f"{label} must be numeric or None") from error

        if not math.isfinite(score) or not 0.0 <= score <= 100.0:
            raise ValueError(f"{label} must be finite and between 0 and 100")

        return score

    @staticmethod
    def _validated_weight(value):
        if isinstance(value, bool):
            raise ValueError("Criterion weight must be numeric")

        try:
            weight = float(value)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError("Criterion weight must be numeric") from error

        if not math.isfinite(weight) or weight < 0:
            raise ValueError("Criterion weight must be finite and non-negative")

        return weight
