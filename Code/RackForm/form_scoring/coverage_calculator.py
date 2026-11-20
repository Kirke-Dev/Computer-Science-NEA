
def calculate_criterion_coverage(stats, rep_duration):
    """Return the percentage of the repetition reliably observed."""
    if rep_duration <= 0:
        return 0.0

    observed_duration = max(0.0, stats["observed_duration"])
    return min(observed_duration / rep_duration, 1.0) * 100


def calculate_overall_coverage(criteria, criterion_stats, rep_duration):
    """Return weighted overall coverage and individual criterion coverage."""
    total_weight = sum(
        criterion["weight"]
        for criterion in criteria
        if criterion["weight"] > 0
    )

    if total_weight == 0:
        return 0.0, {}

    criterion_coverages = {}
    weighted_coverage = 0.0

    for criterion in criteria:
        weight = criterion["weight"]

        if weight <= 0:
            continue

        name = criterion["name"]
        stats = criterion_stats[name]

        coverage = calculate_criterion_coverage(
            stats,
            rep_duration
        )

        criterion_coverages[name] = coverage
        weighted_coverage += coverage * weight

    overall_coverage = weighted_coverage / total_weight

    return overall_coverage, criterion_coverages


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
