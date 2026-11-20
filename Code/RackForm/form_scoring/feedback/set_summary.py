def calculate_average(total, divisor):
    if divisor == 0:
        return None
    return total / divisor

def build_set_summary(repetitions):
    """Summarise completed repetitions, including invalid repetitions."""
    scores = [
        rep["score"]
        for rep in repetitions
        if rep["score"] is not None
    ]
    coverages = [rep["coverage"] for rep in repetitions]
    criterion_coverages = [
        rep["scored_criterion_coverage"]
        for rep in repetitions
    ]

    return {
        "completed_reps": len(repetitions),
        "scored_reps": len(scores),
        "score": calculate_average(sum(scores), len(scores)),
        "coverage": calculate_average(
            sum(coverages), len(coverages)
        ),
        "scored_criterion_coverage": calculate_average(
            sum(criterion_coverages), len(criterion_coverages)
        ),
        "repetitions": list(repetitions),
    }