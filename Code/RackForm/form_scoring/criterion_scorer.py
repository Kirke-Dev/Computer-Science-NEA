def score_criterion(criterion, stats, scoreable):
    """Return only the criterion information required by set feedback."""
    score = None

    if scoreable:
        if criterion["kind"] == "threshold":
            observed_duration = stats["observed_duration"]
            if observed_duration > 0:
                violation_duration = min(
                    stats["violation_duration"],
                    observed_duration
                )
                violation_ratio = (
                    violation_duration / observed_duration
                )
                penalty = (100 * violation_ratio * criterion["severity_multiplier"])
                score = max(0.0, 100 - penalty)

        else:
            measured_value = get_endpoint_value(
                criterion["measurement"],
                stats
            )

            if measured_value is not None:
                score = score_endpoint(criterion, measured_value)

    return {
        "score": clamp_score(score),
        "weight": criterion["weight"],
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
        raise ValueError(
            "Endpoint target_type must be 'min' or 'max'"
        )

    return 100 * max(0.0, 1 - deviation / tolerance)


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
