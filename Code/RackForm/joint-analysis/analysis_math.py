import numpy as np
import math

def calculate_angles(a, b, c):
    """Calculate the angle between 3 landmarks, with b as the vertex."""
    ba = np.array([a.x - b.x, a.y - b.y, a.z - b.z])
    bc = np.array([c.x - b.x, c.y - b.y, c.z - b.z])

    dot_product = np.dot(ba, bc)
    mag_ba = np.linalg.norm(ba)
    mag_bc = np.linalg.norm(bc)

    # Coincident landmarks cannot define an angle.
    if mag_ba == 0 or mag_bc == 0:
        return 0.0

    # Clamp rounding errors before converting the result from radians to degrees.
    cos_angle = max(-1.0, min(1.0, dot_product / (mag_ba * mag_bc)))

    return math.degrees(math.acos(cos_angle))


