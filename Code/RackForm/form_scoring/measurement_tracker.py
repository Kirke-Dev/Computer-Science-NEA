import math

def create_rep_state(rep_number, start_time, criteria):
    """Create the measurements and timing state for an active repetition."""
    return {
        "rep_number": rep_number,
        "start_time": start_time,
        "last_timestamp": None,
        "criterion_stats": {
            criterion["name"]: create_criterion_stats()
            for criterion in criteria
            if criterion["weight"] > 0
        },
    }


def create_criterion_stats():
    """Create measurement statistics for one criterion."""
    return {
        "observed_duration": 0.0,
        "violation_duration": 0.0,
        "previous_available": False,
        "previous_active": False,
        "previous_timestamp": None,
        "last_available_timestamp": None,
        "violation_start": None,
        "violations": [],
        "sample_count": 0,
        "minimum": None,
        "maximum": None,
        "minimum_timestamp": None,
        "maximum_timestamp": None,
    }


def parse_angle(value):
    """Return a finite angle as a float, or None when unavailable."""
    if value is None:
        return None
    try:
        angle = float(value)
    except (TypeError, ValueError):
        return None
    return angle if math.isfinite(angle) else None


def update_measurement(stats, angle, timestamp, max_sample_gap):
    """Record an angle and return its reliable interval since last sample."""
    available = angle is not None
    previous_available_timestamp = stats["last_available_timestamp"]

    if available:
        stats["sample_count"] += 1
        if stats["minimum"] is None or angle < stats["minimum"]:
            stats["minimum"] = angle
            stats["minimum_timestamp"] = timestamp
        if stats["maximum"] is None or angle > stats["maximum"]:
            stats["maximum"] = angle
            stats["maximum_timestamp"] = timestamp
        stats["last_available_timestamp"] = timestamp

    previous_timestamp = stats["previous_timestamp"]
    interval = (
        timestamp - previous_timestamp
        if previous_timestamp is not None else None
    )
    valid_interval = (
        available
        and stats["previous_available"]
        and interval is not None
        and 0 < interval <= max_sample_gap
    )

    if valid_interval:
        stats["observed_duration"] += interval

    stats["previous_available"] = available
    stats["previous_timestamp"] = timestamp
    return (
        available,
        interval if valid_interval else None,
        previous_available_timestamp,
    )