def build_feedback(criterion_results, scored_weight):
    """Return scored criteria ranked by their contribution to score loss."""
    if scored_weight <= 0:
        return []

    feedback = []
    for name, result in criterion_results.items():
        score = result["score"]
        if score is None or score >= 100:
            continue

        feedback.append({
            "criterion": name,
            "angle_name": result["angle_name"],
            "criterion_type": result["criterion_type"],
            "measurement": result["measurement"],
            "severity": result["severity"],
            "score": score,
            "score_loss": (
                result["weight"] * (100 - score) / scored_weight
            ),
            "message": result["message"],
            "measured_value": result["measured_value"],
            "target": result["target"],
            "target_type": result["target_type"],
            "tolerance": result["tolerance"],
            "observed_duration": result["observed_duration"],
            "violation_duration": result["violation_duration"],
            "violations": [
                violation.copy() for violation in result["violations"]
            ],
            "minimum_timestamp": result["minimum_timestamp"],
            "maximum_timestamp": result["maximum_timestamp"],
        })

    return sorted(
        feedback,
        key=lambda item: item["score_loss"],
        reverse=True
    )