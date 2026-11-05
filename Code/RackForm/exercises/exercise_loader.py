import json
from .exercise import Exercise

def load_file(filename):
    with open(filename) as file:
        file = json.load(file)
    return file

def parse_exercise_file(file):
    name = file['name']
    ex_id = file['id']
    angles = file['angles']
    state_machine = file['state_machine']
    thresholds = file['thresholds']    
    return [name, ex_id, angles, state_machine, thresholds]
    
def load_exercise(filename):
    exercise_file = load_file(filename)
    parsed_file = parse_exercise_file(exercise_file)
    return Exercise(*parsed_file)

