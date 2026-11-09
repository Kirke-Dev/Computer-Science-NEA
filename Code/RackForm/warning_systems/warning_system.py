import math
import time


class WarningSystem:
    """Prioritise active warnings and enforce notification timeouts."""

    def __init__(self, alert_values, alert_patterns):
        self.alert_values = alert_values
        self.alert_patterns = alert_patterns
        self.current_alert = None
        self._last_triggered = {}

    def _prioritise(self, thresholds):
        """Return the most severe exceeded threshold."""
        if not thresholds:
            return None
        return min(
            thresholds,
            key=lambda threshold: self.alert_values[threshold.get_severity()]
        )

    @staticmethod
    def _get_timeout(pattern):
        """Return the configured timeout for the given pattern"""
        timeout = pattern.get("timeout", pattern.get("cooldown", 0))
        try:
            timeout = float(timeout)
        except (TypeError, ValueError) as error:
            raise ValueError("Alert timeout must be a number") from error

        if not math.isfinite(timeout) or timeout < 0:
            raise ValueError(
                "Alert timeout must be a finite, non-negative number"
            )

        return timeout

    def alert(self, thresholds, timestamp=None):
        """Update the active warning and return a notification when due.

        The active warning remains available through ``current_alert`` so it
        can stay on screen. This method returns a notification event only when
        the timeout for that severity has elapsed.
        """
        alerted_threshold = self._prioritise(thresholds)
        if alerted_threshold is None:
            self.current_alert = None
            return None

        severity = alerted_threshold.get_severity()
        pattern = self.alert_patterns[severity]
        self.current_alert = {
            "severity": severity,
            "message": alerted_threshold.get_message(),
            "pattern": pattern
        }

        current_time = (
            time.monotonic() if timestamp is None else float(timestamp)
        )
        if not math.isfinite(current_time):
            raise ValueError("Alert timestamp must be finite")

        timeout = self._get_timeout(pattern)
        last_triggered = self._last_triggered.get(severity)

        if (
            last_triggered is not None
            and current_time - last_triggered < timeout
        ):
            return None

        self._last_triggered[severity] = current_time
        return self.current_alert.copy()
