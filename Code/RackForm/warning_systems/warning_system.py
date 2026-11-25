import time

from number_validation import finite_number, positive_number


class WarningSystem:
    """Select one active warning, allowing only higher severity to pre-empt it."""

    def __init__(self, alert_values, alert_patterns):
        if not isinstance(alert_values, dict) or not isinstance(alert_patterns, dict):
            raise TypeError("Alert values and patterns must be dictionaries")
        if set(alert_values) != set(alert_patterns):
            raise ValueError("Every warning severity needs a matching pattern")

        self.alert_values = alert_values
        self.alert_patterns = alert_patterns
        self.current_alert = None

        # Store the last notification time separately for each issue.
        self._last_triggered = {}
        self._active_key = None

    @staticmethod
    def _threshold_key(threshold):
        """Return a stable identity for an individual threshold issue."""
        severity = threshold.get_severity()

        try:
            issue_name = threshold.get_name()
        except AttributeError:
            issue_name = threshold.get_message()

        return severity, issue_name

    def _prioritise(self, thresholds):
        """Return the most severe active threshold; lower rank means higher."""
        if not thresholds:
            return None

        return min(
            thresholds,
            key=lambda threshold: self.alert_values[
                threshold.get_severity()
            ],
        )

    @staticmethod
    def _get_timeout(pattern):
        """Return a validated repeat interval in seconds."""
        timeout = pattern.get("timeout", pattern.get("cooldown", 0))
        return positive_number(timeout, "Alert repeat interval")

    def alert(self, thresholds, timestamp=None):
        """Return a notification when the selected unresolved issue is due."""
        current_time = finite_number(
            time.monotonic() if timestamp is None else timestamp,
            "Alert timestamp",
        )

        if not thresholds:
            self.current_alert = None
            self._active_key = None
            self._last_triggered.clear()
            return None

        active_by_key = {
            self._threshold_key(threshold): threshold
            for threshold in thresholds
        }
        active_keys = set(active_by_key)

        # Forget notification history for issues that have cleared.
        for key in tuple(self._last_triggered):
            if key not in active_keys:
                del self._last_triggered[key]

        current_threshold = active_by_key.get(self._active_key)

        if current_threshold is None:
            # The previous issue has cleared. Select the highest priority
            # issue that remains active.
            selected = self._prioritise(thresholds)

        else:
            current_rank = self.alert_values[
                current_threshold.get_severity()
            ]

            higher_priority = [
                threshold
                for threshold in thresholds
                if self.alert_values[threshold.get_severity()]
                < current_rank
            ]

            # Same- and lower-severity issues cannot replace the active one.
            # Only a strictly higher-priority issue can pre-empt it.
            selected = (
                self._prioritise(higher_priority)
                if higher_priority
                else current_threshold
            )

        key = self._threshold_key(selected)
        severity = selected.get_severity()
        pattern = self.alert_patterns[severity]

        self._active_key = key
        self.current_alert = {
            "severity": severity,
            "message": selected.get_message(),
            "pattern": pattern,
        }

        timeout = self._get_timeout(pattern)
        last_triggered = self._last_triggered.get(key)

        # Keep the current warning displayed, but only emit another
        # notification when its repeat interval has elapsed.
        if (
            last_triggered is not None
            and current_time - last_triggered < timeout
        ):
            return None

        self._last_triggered[key] = current_time
        return self.current_alert.copy()
