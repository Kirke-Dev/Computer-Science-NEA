import json
from .warning_system import Warning_System

def load_file(filename):
    with open(filename) as file:
        file = json.load(file)
    return file

def parse_warning_file(file):
    alert_values = file[alert_values]
    alert_patterns = file[alert_patterns]  
    return [alert_values, alert_patterns]

def load_warning_systems(filename):
    alerts_file = load_file(filename)
    parsed_file = parse_warning_file(alerts_file)
    Warning_System(*parsed_file)
    


