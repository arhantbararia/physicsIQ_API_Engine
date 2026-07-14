from fastapi import APIRouter, Depends, status, Query, Response
from sqlalchemy.orm import Session
from typing import List, Optional
from src.database.session import get_db
from src.models.rule import RuleCreate, RuleUpdate, RuleResponse
from src.services import rule_service

router = APIRouter(prefix="/rules", tags=["rules"])

@router.post("", response_model=RuleResponse, status_code=status.HTTP_201_CREATED)
def create_rule(rule_in: RuleCreate, db: Session = Depends(get_db)):
    """
    Create a new physics rule.
    """
    return rule_service.create_rule(db, rule_in)

@router.get("", response_model=List[RuleResponse])
def list_rules(
    asset_type: Optional[str] = None,
    active: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """
    List rules with optional filtering by asset_type and active status.
    """
    return rule_service.get_rules(db, asset_type=asset_type, active=active)

@router.get("/{id}", response_model=RuleResponse)
def get_rule(id: str, db: Session = Depends(get_db)):
    """
    Retrieve a specific rule by its integer ID or string rule_id.
    """
    return rule_service.get_rule_by_id(db, id)

@router.put("/{id}", response_model=RuleResponse)
def update_rule(id: str, rule_in: RuleUpdate, db: Session = Depends(get_db)):
    """
    Partially update an existing rule by its integer ID or string rule_id.
    """
    return rule_service.update_rule(db, id, rule_in)

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(id: str, db: Session = Depends(get_db)):
    """
    Soft-delete a specific rule by its integer ID or string rule_id.
    """
    rule_service.delete_rule(db, id)
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/{id}/versions", response_model=List[RuleResponse])
def get_rule_versions(id: str, db: Session = Depends(get_db)):
    """
    Return all historical versions of a rule in descending version order.
    """
    return rule_service.get_rule_versions(db, id)

@router.get("/{id}/versions/current", response_model=RuleResponse)
def get_current_rule_version(id: str, db: Session = Depends(get_db)):
    """
    Return the currently active version of a rule.
    """
    return rule_service.get_rule_by_id(db, id)

@router.get("/{id}/versions/{version}", response_model=RuleResponse)
def get_rule_version(id: str, version: int, db: Session = Depends(get_db)):
    """
    Return a specific historical version of a rule.
    """
    return rule_service.get_rule_version(db, id, version)
