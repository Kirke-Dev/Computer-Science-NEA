class WarningSystem:
    """Class dealing with the prioritisation of alerts and providing the correct pattern"""
    def __init__(self, alert_values, alert_patterns):
        self.alert_values = alert_values
        self.alert_patterns = alert_patterns
        self.current_alert = None

    def _prioritise(self, thresholds):
        """Return the most severe exceeded threshold."""
        if not thresholds:
            return None
        return min(
            thresholds,
            key=lambda threshold: self.alert_values[threshold.get_severity()]
        )

    def alert(self, thresholds):
        """Select the highest-priority warning and return its alert information."""
        alerted_threshold = self._prioritise(thresholds)
        if alerted_threshold is None:
            self.current_alert = None
            return None
        severity = alerted_threshold.get_severity()
        self.current_alert = {
            "severity": severity,
            "message": alerted_threshold.get_message(),
            "pattern": self.alert_patterns[severity]
        }
        return self.current_alert