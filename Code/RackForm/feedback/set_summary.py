
import math

GRADES = ((90.0, "A*"),
          (80.0, "A"),
          (70.0, "B"),
          (60.0, "C"),
          (50.0, "D"),
          (40.0, "E"))

def build_set_summary(statistics):
    """Transform an accumulator snapshot into a compact set summary."""

    if not isinstance(statistics, dict):
        raise TypeError("Set statistics must be a dictionary")

    completed_reps = _count(statistics, "completed_reps")
    valid_reps = _count(statistics, "valid_reps")
    scored_reps = _count(statistics, "scored_reps")
    partially_assessed_reps = _count(
        statistics, "partially_assessed_reps"
    )
    insufficient_reps = _count(statistics, "insufficient_reps")
    total_score = _finite_number(statistics, "total_score")
    issues = statistics.get("issues")

    if not isinstance(issues, dict):
        raise TypeError("Set issue statistics must be a dictionary")

    if valid_reps > completed_reps or scored_reps > completed_reps:
        raise ValueError("Set repetition counts are inconsistent")

    if scored_reps == 0:
        average_score = None

        if total_score != 0:
            raise ValueError("Unscored set cannot have a score total")
    else:
        average_score = total_score / scored_reps

    grade = score_to_grade(average_score)

    priority_issues = []

    for message, issue_stats in issues.items():
        if not isinstance(message, str) or not message:
            raise ValueError("Issue messages must be non-empty strings")

        if not isinstance(issue_stats, dict):
            raise TypeError("Each issue statistic must be a dictionary")

        assessed_reps = _count(issue_stats, "assessed_reps")
        occurrences = _count(issue_stats, "affected_reps")
        total_score_impact = _finite_number(
            issue_stats, "total_score_impact"
        )

        if occurrences > assessed_reps:
            raise ValueError(
                "Issue occurrences cannot exceed assessed repetitions"
            )

        if assessed_reps > completed_reps:
            raise ValueError(
                "Issue assessments cannot exceed completed repetitions"
            )

        if total_score_impact < 0:
            raise ValueError("Issue score impact cannot be negative")

        if assessed_reps == 0 or occurrences == 0:
            continue

        priority_issues.append({
            "message": message,
            "occurrences": occurrences,
            "assessed_reps": assessed_reps,
            "frequency": 100.0 * occurrences / assessed_reps,
            "average_score_impact": (
                total_score_impact / assessed_reps
            ),
        })

    priority_issues.sort(
        key=lambda issue: (
            -issue["average_score_impact"],
            -issue["frequency"],
            issue["message"],
        )
    )

    return {
        "completed_reps": completed_reps,
        "valid_reps": valid_reps,
        "scored_reps": scored_reps,
        "partially_assessed_reps": partially_assessed_reps,
        "insufficient_reps": insufficient_reps,
        "score": average_score,
        "grade": grade,
        "priority_issues": priority_issues,
    }


def score_to_grade(score):
    """Convert a 0-100 score to the project's default A*-F grade.

    The analysis specifies A*-F grades but does not define boundaries. These
    defaults are explicit and can be adjusted in one place.
    """
    if score is None:
        return None

    score = float(score)
    if not math.isfinite(score) or not 0.0 <= score <= 100.0:
        raise ValueError("Form score must be finite and between 0 and 100")

    for boundary, grade in GRADES:
        if score >= boundary:
            return grade

    return "F"


def _count(values, key):
    """Read a non-negative integer statistic."""
    value = values.get(key)

    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{key} must be a non-negative integer")

    return value


def _finite_number(values, key):
    """Read a finite numeric statistic."""
    value = values.get(key)

    if isinstance(value, bool):
        raise ValueError(f"{key} must be numeric")

    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{key} must be numeric") from error

    if not math.isfinite(number):
        raise ValueError(f"{key} must be finite")

    return number
