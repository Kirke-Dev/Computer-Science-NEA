import math


def update_violation(
    stats,
    threshold_state,
    available,
    current_time,
    valid_interval,
    rep_start,
):
    """Add confirmed violation time without retaining individual episodes."""
    if not available:
        return

    state_available = threshold_state.get("available", available)
    if not state_available:
        # Do not interpret a missing threshold state as a cleared fault. Keep
        # the last confirmed state until the threshold supplies a valid state.
        return

    active = bool(threshold_state.get("active", False))
    was_active = stats["previous_active"]

    interval_is_valid = (
        valid_interval is not None
        and math.isfinite(valid_interval)
        and valid_interval > 0
    )

    if interval_is_valid:
        if was_active:
            # The previous valid measurement was violating. Count the full
            # reliable interval, including one which ends as the fault clears.
            stats["violation_duration"] += valid_interval

        elif active:
            # A trigger-delay-confirmed fault starts at the first crossing,
            # not at confirmation. Clamp to rep start so prior time is excluded.
            active_since = threshold_state.get("active_since")
            if active_since is not None:
                try:
                    active_since = float(active_since)
                except (TypeError, ValueError, OverflowError):
                    active_since = None

                if active_since is not None and math.isfinite(active_since):
                    start_time = max(active_since, float(rep_start))
                    stats["violation_duration"] += max(
                        0.0,
                        float(current_time) - start_time,
                    )

    stats["previous_active"] = active
