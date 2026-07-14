from typing import Union, List

def check_parameter_present(parameter: str, telemetry: dict) -> bool:
    """
    Check if a parameter is present in the telemetry dictionary.
    
    Args:
        parameter: The parameter name to look for.
        telemetry: The telemetry dictionary.
        
    Returns:
        True if the parameter exists in telemetry, False otherwise.
    """
    return parameter in telemetry

def evaluate_rule(operator: str, observed: Union[float, int], threshold: Union[float, int, List[Union[float, int]]]) -> str:
    """
    Deterministically evaluate an observed value against a threshold using a specified operator.
    
    Args:
        operator: The comparison operator (LT, GT, LTE, GTE, EQ, BETWEEN).
        observed: The telemetry value observed.
        threshold: The threshold limit (or list of [min, max] for BETWEEN).
        
    Returns:
        "PASSED" if the condition is satisfied, "VIOLATED" otherwise.
        
    Raises:
        ValueError: If an unsupported operator is provided or if BETWEEN threshold is invalid.
    """
    if operator == "LT":
        return "PASSED" if observed < threshold else "VIOLATED"
    elif operator == "GT":
        return "PASSED" if observed > threshold else "VIOLATED"
    elif operator == "LTE":
        return "PASSED" if observed <= threshold else "VIOLATED"
    elif operator == "GTE":
        return "PASSED" if observed >= threshold else "VIOLATED"
    elif operator == "EQ":
        return "PASSED" if observed == threshold else "VIOLATED"
    elif operator == "BETWEEN":
        if not isinstance(threshold, list) or len(threshold) != 2:
            raise ValueError("Threshold must be a list of two elements for BETWEEN operator")
        return "PASSED" if threshold[0] <= observed <= threshold[1] else "VIOLATED"
    else:
        raise ValueError(f"Unsupported operator: {operator}")
