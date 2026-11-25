def calculate_criterion_coverage(stats, rep_duration):
    """Return the percentage of the repetition reliably observed."""
    if rep_duration <= 0:
        return 0.0

    observed_duration = max(0.0, stats["observed_duration"])
    return min(observed_duration / rep_duration, 1.0) * 100


def is_criterion_scoreable(
    stats,
    coverage,
    minimum_coverage,
    minimum_samples
):
    """Check whether a criterion has enough reliable measurements."""
    return (
        stats["observed_duration"] > 0
        and stats["sample_count"] >= minimum_samples
        and coverage >= minimum_coverage * 100
    )
