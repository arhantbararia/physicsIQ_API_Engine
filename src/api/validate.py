from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.database.session import get_db
from src.models.validation import ValidationRequest
from src.models.evidence import ValidationResponse
from src.database.models import Rule, ValidationAudit
from src.services.validation_service import validate_asset
from datetime import datetime, timezone
import logging

router = APIRouter(prefix="/validate", tags=["validation"])
logger = logging.getLogger(__name__)

@router.post("", response_model=ValidationResponse)
def validate_telemetry(request: ValidationRequest, db: Session = Depends(get_db)):
    """
    Validate asset telemetry against applicable physics rules.
    """
    # 1. Validate telemetry is not empty
    if not request.telemetry:
        raise HTTPException(status_code=422, detail="Telemetry payload must not be empty")

    # 2. Get active rules
    active_rules = db.query(Rule).filter(
        Rule.asset_type == request.asset_type.value, 
        Rule.active == True,
        Rule.effective_to.is_(None)
    ).all()
    
    if not active_rules:
        raise HTTPException(
            status_code=422, 
            detail=f"No active rules found for asset type {request.asset_type.value}"
        )
        
    # 3. Generate evaluated_at at boundary
    evaluated_at = datetime.now(timezone.utc).isoformat()
    
    # 4. Orchestrate validation
    result_dict = validate_asset(
        asset_type=request.asset_type.value,
        telemetry=request.telemetry,
        active_rules=active_rules,
        evaluated_at=evaluated_at,
        asset_id=request.asset_id
    )
    
    # 5. Write to audit trail
    audit_record = ValidationAudit(
        asset_type=result_dict["asset_type"],
        asset_id=result_dict["asset_id"],
        telemetry=request.telemetry,
        decision=result_dict["decision"],
        overall_score=result_dict["overall_score"],
        evidence=result_dict["evidence"],
        domain_scores=result_dict["domain_scores"],
        rules_evaluated=len(result_dict["evidence"])
    )
    
    db.add(audit_record)
    db.commit()
    
    return ValidationResponse(**result_dict)
