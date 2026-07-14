from typing import List, Dict, Any

DOMAIN_MAP = {
    "UPS": "electrical",
    "PDU": "electrical",
    "GENERATOR": "electrical",
    "TRANSFORMER": "electrical",
    "BATTERY": "electrical",
    "CRAC": "thermal",
    "CHILLER": "thermal",
    "COOLING_TOWER": "thermal",
    "AHU": "thermal",
    "PUMP": "mechanical"
}

def compute_score(evidence_records: List[Dict[str, Any]]) -> int:
    """
    Compute the overall score based on deductions from evidence records.
    
    Args:
        evidence_records: A list of evidence record dictionaries.
        
    Returns:
        The final score (0-100).
    """
    base_score = 100
    deductions = 0
    
    for record in evidence_records:
        verdict = record.get("verdict")
        severity = record.get("severity")
        
        if verdict == "VIOLATED":
            if severity == "critical":
                deductions += 30
            elif severity == "warning":
                deductions += 10
            elif severity == "info":
                deductions += 2
        elif verdict == "UNKNOWN":
            deductions += 5
            
    final_score = max(0, base_score - deductions)
    return final_score

def determine_decision(score: int, evidence_records: List[Dict[str, Any]]) -> str:
    """
    Determine the decision state based on the score and evidence records.
    
    Priority:
    1. Any critical violation present -> BLOCKED
    2. Any UNKNOWN verdict present -> IMT_REVIEW_REQUIRED
    3. Score 31-60 -> IMT_REVIEW_REQUIRED
    4. Only warning/info violations, no critical, no unknown -> PROCEED_WITH_CAUTION
    5. All PASSED, score 100 -> SAFE_TO_PROCEED
    """
    has_critical = any(r.get("verdict") == "VIOLATED" and r.get("severity") == "critical" for r in evidence_records)
    has_unknown = any(r.get("verdict") == "UNKNOWN" for r in evidence_records)
    has_violation = any(r.get("verdict") == "VIOLATED" for r in evidence_records)
    
    if has_critical:
        return "BLOCKED"
    if has_unknown:
        return "IMT_REVIEW_REQUIRED"
    if 31 <= score <= 60:
        return "IMT_REVIEW_REQUIRED"
    if has_violation and score >= 61:
        return "PROCEED_WITH_CAUTION"
    
    return "SAFE_TO_PROCEED"

def compute_domain_scores(evidence_records: List[Dict[str, Any]], asset_type: str) -> List[Dict[str, Any]]:
    """
    Compute scores and violations per domain.
    """
    domain = DOMAIN_MAP.get(asset_type, "unknown")
    score = compute_score(evidence_records)
    violated_rules = sum(1 for r in evidence_records if r.get("verdict") == "VIOLATED")
    
    return [{"domain": domain, "score": score, "violated_rules": violated_rules}]
