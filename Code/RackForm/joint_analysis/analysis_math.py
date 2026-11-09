
    
  
import math

import numpy as np


def calculate_angle(a, b, c, image_width, image_height):
    """Calculate a 3D joint angle using image-scaled landmark coordinates.

    MediaPipe normalises x by image width and y by image height. Its z value
    is approximately on the same scale as x, so x and z are scaled by image
    width while y is scaled by image height. The resulting coordinates are
    pixel-equivalent, not true metric 3D measurements.
    """
    if image_width <= 0 or image_height <= 0:
        raise ValueError("Image width and height must be positive")

    ba = np.array([
        (a.x - b.x) * image_width,
        (a.y - b.y) * image_height,
        (a.z - b.z) * image_width
    ], dtype=float)
    bc = np.array([
        (c.x - b.x) * image_width,
        (c.y - b.y) * image_height,
        (c.z - b.z) * image_width
    ], dtype=float)

    mag_ba = np.linalg.norm(ba)
    mag_bc = np.linalg.norm(bc)

    # Coincident landmarks cannot define a reliable angle.
    if mag_ba <= 1e-9 or mag_bc <= 1e-9:
        return None

    dot_product = np.dot(ba, bc)
    cos_angle = dot_product / (mag_ba * mag_bc)
    cos_angle = np.clip(cos_angle, -1.0, 1.0)

    angle = math.degrees(math.acos(cos_angle))
    if not math.isfinite(angle):
        return None

    return angle

