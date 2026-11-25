"""functions for validating number types and catching errors"""
import math

def number(value, label):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{label} must be numeric") from error
    if not math.isfinite(number):
        raise ValueError(f"{label} must be finite")
    return number

def positive_number(value, label):
    validated = number(value, label)
    if validated <= 0:
        raise ValueError(f"{label} must be positive")
    return validated


def non_negative_number(value, label):
    validated = number(value, label)
    if validated < 0:
        raise ValueError(f"{label} must be non-negative")
    return validated

def finite_number(value, label):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{label} must be numeric") from error
    if not math.isfinite(number):
        raise ValueError(f"{label} must be finite")
    return number

def fraction(value, label):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{label} must be a number") from error

    if not math.isfinite(number) or not 0 <= number <= 1:
        raise ValueError(f"{label} must be between 0 and 1")
    return number
