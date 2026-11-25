import math

def create_rep_state(rep_number, start_time, criteria):
    """Create temporary measurement state for one active repetition."""
    return {
        "rep_number": rep_number,
        "start_time": start_time,
        "last_timestamp": None,
        "criterion_stats": {
            criterion["name"]: create_criterion_stats(criterion["kind"])
            for criterion in criteria
            if criterion["weight"] > 0
        },
    }


def create_criterion_stats(kind):
    """Create shared timing data and only the values a criterion needs."""
    stats = {
        "observed_duration": 0.0,
        "previous_timestamp": None,
        "sample_count": 0,
    }

    if kind == "threshold":
        stats.update({
            "violation_duration": 0.0,
            "previous_active": False,
        })
    elif kind == "endpoint":
        stats.update({
            "minimum": None,
            "maximum": None,
        })
    else:
        raise ValueError(f"Unsupported criterion kind: {kind!r}")

    return stats


def parse_angle(value):
    """Return a finite angle as a float, or None when unavailable."""
    if value is None or isinstance(value, bool):
        return None
    try:
        angle = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return angle if math.isfinite(angle) else None


def update_measurement(stats, angle, timestamp, max_sample_gap):
    """Record a valid angle and return its reliable interval.

    This is the common adapter for both criterion types. Thresholds use the
    shared sample count and observed duration; endpoints additionally retain
    their minimum and maximum values. Missing samples never replace the last
    valid timestamp, and intervals longer than ``max_sample_gap`` are rejected.
    """
    timestamp = float(timestamp)
    max_sample_gap = float(max_sample_gap)

    if not math.isfinite(timestamp):
        raise ValueError("Measurement timestamp must be finite")

    if not math.isfinite(max_sample_gap) or max_sample_gap <= 0:
        raise ValueError("Maximum sample gap must be finite and positive")

    previous_timestamp = stats["previous_timestamp"]
    if previous_timestamp is not None and timestamp < previous_timestamp:
        raise ValueError("Measurement timestamps must not go backwards")

    angle = parse_angle(angle)
    if angle is None:
        return False, None

    stats["sample_count"] += 1

    # Only endpoint criteria create these fields; the measurement adapter
    # still handles their validation and timing in exactly the same way.
    if "minimum" in stats:
        if stats["minimum"] is None or angle < stats["minimum"]:
            stats["minimum"] = angle
        if stats["maximum"] is None or angle > stats["maximum"]:
            stats["maximum"] = angle

    interval = (
        timestamp - previous_timestamp
        if previous_timestamp is not None else None
    )
    valid_interval = (
        interval is not None
        and 0 < interval <= max_sample_gap
    )

    if valid_interval:
        stats["observed_duration"] += interval

    # A valid sample always becomes the next reference point, even after a
    # rejected long interval. This prevents the next short interval being lost.
    stats["previous_timestamp"] = timestamp

    return True, interval if valid_interval else None
