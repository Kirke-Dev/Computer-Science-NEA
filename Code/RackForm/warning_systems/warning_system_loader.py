import json

from .warning_system import WarningSystem


def load_file(filename):
    """Load the warning-system configuration from JSON."""
    with open(filename, encoding="utf-8") as file:
        return json.load(file)


def parse_warning_file(file):
    """Extract the severity rankings and alert patterns."""
    return file["alert_values"], file["alert_patterns"]


def load_warning_systems(filename = 'alert.json'):
    """Load and return a configured WarningSystem instance."""
    alerts_file = load_file(filename)
    parsed_file = parse_warning_file(alerts_file)
    return WarningSystem(*parsed_file)
