def score_criterion(criterion, stats, coverage, rep_start, scoreable):
    """Return a criterion score and the measurements explaining that score."""
    measured_value = None
    score = None

    if scoreable:
        if criterion["kind"] == "threshold":
            observed_duration = stats["observed_duration"]
            if observed_duration > 0:
                violation_duration = min(
                    stats["violation_duration"], observed_duration
                )
                violation_ratio = violation_duration / observed_duration
                penalty = (
                    100 * violation_ratio
                    * criterion["severity_multiplier"]
                )
                score = max(0.0, 100 - penalty)
        else:
            measured_value = get_endpoint_value(
                criterion["measurement"], stats
            )
            if measured_value is not None:
                score = score_endpoint(criterion, measured_value)

    minimum_timestamp = stats["minimum_timestamp"]
    maximum_timestamp = stats["maximum_timestamp"]

    return {
        "angle_name": criterion["angle_name"],
        "criterion_type": criterion["kind"],
        "measurement": criterion["measurement"],
        "severity": criterion["severity"],
        "severity_multiplier": criterion["severity_multiplier"],
        "weight": criterion["weight"],
        "score": clamp_score(score),
        "coverage": coverage,
        "observed_duration": stats["observed_duration"],
        "violation_duration": stats["violation_duration"],
        "measured_value": measured_value,
        "target": criterion["target"],
        "target_type": criterion["target_type"],
        "tolerance": criterion["score_tolerance"],
        "violations": [
            violation.copy() for violation in stats["violations"]
        ],
        "minimum_timestamp": relative_time(
            minimum_timestamp, rep_start
        ),
        "maximum_timestamp": relative_time(
            maximum_timestamp, rep_start
        ),
        "message": criterion["message"],
    }


def get_endpoint_value(measurement, stats):
    """Return the minimum or maximum angle recorded during the repetition."""
    if measurement == "min":
        return stats["minimum"]
    if measurement == "max":
        return stats["maximum"]
    raise ValueError(f"Unsupported endpoint measurement: {measurement}")


def score_endpoint(criterion, measured_value):
    """Score an endpoint according to its target boundary and tolerance."""
    target = criterion["target"]
    tolerance = criterion["score_tolerance"]

    if criterion["target_type"] == "min":
        deviation = max(0.0, target - measured_value)
    elif criterion["target_type"] == "max":
        deviation = max(0.0, measured_value - target)
    else:
        raise ValueError("Endpoint target_type must be 'min' or 'max'")

    return 100 * max(0.0, 1 - deviation / tolerance)


def relative_time(timestamp, rep_start):
    """Return a measurement timestamp relative to repetition start."""
    if timestamp is None:
        return None
    return round(timestamp - rep_start, 3)


def clamp_score(score):
    """Keep a calculated score within the expected 0-100 range."""
    if score is None:
        return None
    return max(0.0, min(100.0, score))


def calculate_rep_score(criterion_results):
    """Return the weighted average of all criteria with a usable score."""
    scored_weight = 0.0
    weighted_score = 0.0

    for result in criterion_results.values():
        score = result["score"]
        weight = result["weight"]
        if score is None or weight <= 0:
            continue
        scored_weight += weight
        weighted_score += score * weight

    if scored_weight == 0:
        return None, 0.0
    return weighted_score / scored_weight, scored_weight