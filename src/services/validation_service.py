from typing import Dict, Any, List
from src.validators.rule_evaluator import check_parameter_present, evaluate_rule
from src.evidence.evidence_engine import build_evidence
from src.scorecard.scorecard_engine import compute_score, determine_decision, compute_domain_scores
import logging
import json
import time

logger = logging.getLogger(__name__)

def validate_asset(
    asset_type: str,
    telemetry: Dict[str, float | int],
    active_rules: List[Any],
    evaluated_at: str,
    asset_id: str = None
) -> Dict[str, Any]:
    """
    Deterministically validate asset telemetry against applicable physics rules.
    """
    start_time = time.time()
    
    # 1. Filter active_rules to those matching asset_type
    filtered_rules = [r for r in active_rules if r.asset_type == asset_type]
    
    logger.info(json.dumps({
        "event": "Validation triggered",
        "asset_type": asset_type,
        "asset_id": asset_id,
        "telemetry_keys": list(telemetry.keys()),
        "rule_count": len(filtered_rules)
    }))
    
    evidence_records = []
    
    # 2. For each rule
    for rule_obj in filtered_rules:
        # Convert SQLAlchemy Rule object to dict for evidence engine
        rule_dict = {
            "rule_id": rule_obj.rule_id,
            "parameter": rule_obj.parameter,
            "operator": rule_obj.operator,
            "threshold": rule_obj.threshold,
            "unit": rule_obj.unit,
            "severity": rule_obj.severity,
            "standard": rule_obj.standard,
            "section": rule_obj.section
        }
        
        if not check_parameter_present(rule_obj.parameter, telemetry):
            evidence = build_evidence(rule_dict, None, "UNKNOWN", evaluated_at)
        else:
            observed = telemetry[rule_obj.parameter]
            verdict = evaluate_rule(rule_obj.operator, observed, rule_obj.threshold)
            evidence = build_evidence(rule_dict, observed, verdict, evaluated_at)
            
            if verdict == "VIOLATED":
                logger.warning(json.dumps({
                    "event": "Rule violated",
                    "rule_id": rule_obj.rule_id,
                    "parameter": rule_obj.parameter,
                    "observed": observed,
                    "threshold": rule_obj.threshold,
                    "severity": rule_obj.severity
                }))
                
        evidence_records.append(evidence)
        
    # 3-6. Calculate scores and decision
    score = compute_score(evidence_records)
    decision = determine_decision(score, evidence_records)
    domain_scores = compute_domain_scores(evidence_records, asset_type)
    
    duration_ms = int((time.time() - start_time) * 1000)
    
    logger.info(json.dumps({
        "event": "Validation complete",
        "asset_type": asset_type,
        "decision": decision,
        "score": score,
        "duration_ms": duration_ms
    }))
    
    # 7. Return ValidationResult dict
    return {
        "asset_type": asset_type,
        "asset_id": asset_id,
        "decision": decision,
        "overall_score": score,
        "domain_scores": domain_scores,
        "evidence": evidence_records,
        "validated_at": evaluated_at
    }
