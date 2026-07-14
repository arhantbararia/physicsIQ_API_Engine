from typing import Union, Optional

def generate_explanation(verdict: str, rule: dict, observed: Optional[Union[float, int]]) -> str:
    """
    Generate a human-readable explanation for a rule evaluation verdict.
    
    Args:
        verdict: "PASSED", "VIOLATED", or "UNKNOWN".
        rule: The rule dictionary containing parameter, threshold, unit, standard, etc.
        observed: The observed telemetry value (None if UNKNOWN).
        
    Returns:
        A formatted explanation string.
    """
    param = rule.get("parameter", "unknown")
    unit = rule.get("unit", "")
    unit_str = unit if unit else ""
    standard = rule.get("standard", "Unknown Standard")
    section = rule.get("section", "Unknown Section")
    threshold = rule.get("threshold")
    rule_id = rule.get("rule_id", "Unknown Rule")

    if verdict == "UNKNOWN":
        return f"Parameter {param} not present in telemetry. Rule {rule_id} could not be evaluated."
    
    elif verdict == "PASSED":
        return f"{param} ({observed}{unit_str}) is within the acceptable range. Compliant with {standard} §{section}."
    
    elif verdict == "VIOLATED":
        return f"{param} ({observed}{unit_str}) exceeded the maximum allowed threshold of {threshold}{unit_str} per {standard} §{section}."
    
    else:
        raise ValueError(f"Invalid verdict: {verdict}")

def build_evidence(rule: dict, observed: Optional[Union[float, int]], verdict: str, evaluated_at: str) -> dict:
    """
    Build a complete evidence record for a rule evaluation.
    
    Args:
        rule: The rule dictionary.
        observed: The observed telemetry value.
        verdict: "PASSED", "VIOLATED", or "UNKNOWN".
        evaluated_at: ISO 8601 timestamp string.
        
    Returns:
        A dictionary representing the evidence record.
    """
    return {
        "rule_id": rule.get("rule_id"),
        "parameter": rule.get("parameter"),
        "observed": observed,
        "threshold": rule.get("threshold"),
        "operator": rule.get("operator"),
        "unit": rule.get("unit"),
        "severity": rule.get("severity"),
        "verdict": verdict,
        "standard": rule.get("standard"),
        "section": rule.get("section"),
        "explanation": generate_explanation(verdict, rule, observed),
        "evaluated_at": evaluated_at
    }
