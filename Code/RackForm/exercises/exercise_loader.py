import json

from .exercise import Exercise


def load_file(filename):
    """Read and return an exercise JSON file."""
    #filename = filename + '.json'
    with open(filename, encoding="utf-8") as file:
        return json.load(file)


def parse_exercise_file(file):
    """Extract the exercise sections passed into the Exercise class."""
    return [
        file["name"],
        file["id"],
        file["angles"],
        file["state_machine"],
        file["thresholds"],
        file.get("endpoints", {})
    ]


def load_exercise(filename):
    """Load an exercise definition and construct its Exercise object."""
    exercise_file = load_file(filename)
    parsed_file = parse_exercise_file(exercise_file)
    return Exercise(*parsed_file)