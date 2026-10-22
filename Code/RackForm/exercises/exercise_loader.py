import json
from .exercise import Exercise

def load_file(filename):
    with open(filename) as file:
        exercise_file = json.load(file)
    return exercise_file

def parse_file(file):
    name = file['name']
    ex_id = file['id']
    angles = file['angles']
    state_machine = file['state_machine']
    thresholds = file['thresholds']    
    return [name, ex_id, angles, state_machine, thresholds]
    

def load_exercise(filename):
    exercise_file = load_file(filename)
    parsed_file = parse_file(exercise_file)
    # there is probably a more efficient way of doing this - try unpack them into the function call.
    return Exercise(*parsed_file)

