import math

import numpy as np


def calculate_angle(a, b, c):
    """Calculate the 3D angle at landmark ``b`` using world coordinates.

    MediaPipe world landmarks are expressed in metres in a body-centred
    coordinate system. They must not be scaled using image dimensions.
    """
    try:
        ba = np.array(
            [a.x - b.x, a.y - b.y, a.z - b.z],
            dtype=float
        )
        bc = np.array(
            [c.x - b.x, c.y - b.y, c.z - b.z],
            dtype=float
        )
    except (AttributeError, TypeError, ValueError):
        return None

    if not np.all(np.isfinite(ba)) or not np.all(np.isfinite(bc)):
        return None

    mag_ba = np.linalg.norm(ba)
    mag_bc = np.linalg.norm(bc)
    if (
        not math.isfinite(mag_ba)
        or not math.isfinite(mag_bc)
        or mag_ba <= 1e-9
        or mag_bc <= 1e-9
    ):
        return None

    cos_angle = np.dot(ba, bc) / (mag_ba * mag_bc)
    cos_angle = np.clip(cos_angle, -1.0, 1.0)
    angle = math.degrees(math.acos(cos_angle))

    return angle if math.isfinite(angle) else None
