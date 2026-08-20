import numpy as np

def calculate_angle(a, b):
    """
    Calculates the angle of the line segment AB with the vertical axis.
    a, b: [x, y] coordinates
    Returns: angle in degrees
    """
    a = np.array(a)
    b = np.array(b)
    
    # Vector AB
    vector = b - a
    
    # Angle with vertical axis (unit vector [0, 1])
    # Using dot product: cos(theta) = (v . vertical) / (|v| * |vertical|)
    # vertical = [0, 1]
    
    vertical = np.array([0, 1])
    
    dot_product = np.dot(vector, vertical)
    norm_vector = np.linalg.norm(vector)
    
    if norm_vector == 0:
        return 0
    
    cos_theta = dot_product / norm_vector
    # Clamp to avoid precision issues
    cos_theta = np.clip(cos_theta, -1.0, 1.0)
    
    angle = np.degrees(np.arccos(cos_theta))
    return angle

def get_distance(a, b):
    """
    Calculates Euclidean distance between two points.
    """
    return np.linalg.norm(np.array(a) - np.array(b))
