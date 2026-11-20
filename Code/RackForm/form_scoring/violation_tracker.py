def close_violation(stats, end_time, rep_start):
    """Close an active violation and store its duration relative to the rep."""
    start_time = stats["violation_start"]
    if start_time is None:
        return

    if end_time is not None:
        end_time = max(start_time, end_time)
        duration = end_time - start_time
        if duration > 0:
            stats["violations"].append({
                "start": round(start_time - rep_start, 3),
                "end": round(end_time - rep_start, 3),
                "duration": round(duration, 3),
            })
    stats["violation_start"] = None


def update_violation(
    stats,
    threshold_state,
    available,
    current_time,
    valid_interval,
    previous_available_timestamp,
    rep_start,
):
    """Accumulate time spent in a confirmed threshold violation.

    A violation starts when the threshold becomes active. Its trigger delay is
    respected and is not itself penalised. Unobserved time gaps are
    never added to the violation duration.
    """
    active = bool(threshold_state.get("active", False)) and available
    was_active = stats["previous_active"]

    if not available:
        if was_active:
            close_violation(
                stats,
                stats["last_available_timestamp"],
                rep_start,
            )
        stats["previous_active"] = False
        return

    if active:
        if was_active and valid_interval is not None:
            stats["violation_duration"] += valid_interval
        elif not was_active:
            stats["violation_start"] = current_time
        elif valid_interval is None:
            close_violation(
                stats,
                previous_available_timestamp,
                rep_start,
            )
            stats["violation_start"] = current_time
    elif was_active:
        if valid_interval is not None:
            stats["violation_duration"] += valid_interval
            close_violation(stats, current_time, rep_start)
        else:
            close_violation(
                stats,
                previous_available_timestamp,
                rep_start,
            )

    stats["previous_active"] = active