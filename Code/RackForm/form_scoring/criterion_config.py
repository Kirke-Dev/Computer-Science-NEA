import math


SEVERITY_MULTIPLIERS = {
    "FORM": 1.0,
    "DANGER": 2.0,
}
EXCLUDED_SEVERITIES = {"INVALID", "FATIGUE"}


def build_criteria(thresholds, endpoints=()):
    """Return independent scoring definitions for both criterion types."""
    criteria = []

    for threshold in thresholds:
        severity = threshold.get_severity()
        if severity in EXCLUDED_SEVERITIES:
            continue
        if severity not in SEVERITY_MULTIPLIERS:
            raise ValueError(
                f"Unsupported scoring severity for "
                f"'{threshold.get_name()}': {severity!r}"
            )

        criterion = {
            "name": threshold.get_name(),
            "angle_name": threshold.get_angle_name(),
            "kind": "threshold",
            "measurement": None,
            "target": threshold.get_value(),
            "target_type": threshold.get_type(),
            "weight": threshold.get_score_weight(),
            "severity": severity,
            "severity_multiplier": SEVERITY_MULTIPLIERS[severity],
            "score_tolerance": None,
            "message": threshold.get_message(),
        }
        validate_criterion(criterion)
        criteria.append(criterion)

    for endpoint in endpoints:
        criterion = {
            "name": endpoint.get_name(),
            "angle_name": endpoint.get_angle_name(),
            "kind": "endpoint",
            "measurement": endpoint.get_measurement(),
            "target": endpoint.get_target(),
            "target_type": endpoint.get_target_type(),
            "weight": endpoint.get_score_weight(),
            "severity": None,
            "severity_multiplier": 1.0,
            "score_tolerance": endpoint.get_score_tolerance(),
            "message": endpoint.get_message(),
        }
        validate_criterion(criterion)
        criteria.append(criterion)

    names = [criterion["name"] for criterion in criteria]
    if len(names) != len(set(names)):
        raise ValueError(
            "Threshold and endpoint names must be unique across an exercise"
        )

    return criteria


def validate_criterion(criterion):
    """Check that a scoring definition contains valid numeric values."""
    if criterion["kind"] not in ("threshold", "endpoint"):
        raise ValueError("Criterion kind must be 'threshold' or 'endpoint'")
    if criterion["target_type"] not in ("min", "max"):
        raise ValueError("Criterion target_type must be 'min' or 'max'")

    if criterion["kind"] == "endpoint":
        if criterion["measurement"] not in ("min", "max"):
            raise ValueError(
                "Endpoint measurement must be either 'min' or 'max'"
            )
    elif criterion["measurement"] is not None:
        raise ValueError("Continuous thresholds do not define a measurement")

    try:
        target = float(criterion["target"])
        weight = float(criterion["weight"])
    except (TypeError, ValueError) as error:
        raise ValueError(
            "Criterion target and weight must be numbers"
        ) from error

    if not math.isfinite(target):
        raise ValueError("Criterion target must be finite")
    if not math.isfinite(weight) or weight < 0:
        raise ValueError("Criterion weight must be finite and non-negative")

    criterion["target"] = target
    criterion["weight"] = weight

    tolerance = criterion["score_tolerance"]
    if criterion["kind"] == "endpoint" and weight > 0:
        if tolerance is None:
            raise ValueError(
                f"Endpoint '{criterion['name']}' requires score_tolerance"
            )
        try:
            tolerance = float(tolerance)
        except (TypeError, ValueError) as error:
            raise ValueError("Score tolerance must be a number") from error
        if not math.isfinite(tolerance) or tolerance <= 0:
            raise ValueError("Score tolerance must be finite and positive")
        criterion["score_tolerance"] = tolerance