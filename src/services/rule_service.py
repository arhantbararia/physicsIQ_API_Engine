from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from src.database.models import Rule
from src.models.rule import RuleCreate, RuleUpdate
from typing import Optional
from datetime import datetime, timezone
import logging
import json

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def create_rule(db: Session, rule_in: RuleCreate):
    """
    Create a new physics rule in the database as version 1.
    """
    rule_data = rule_in.model_dump()
    db_rule = Rule(
        **rule_data,
        version=1,
        effective_from=datetime.now(timezone.utc),
        effective_to=None
    )
    try:
        db.add(db_rule)
        db.commit()
        db.refresh(db_rule)
        logger.info(json.dumps({
            "event": "Rule created",
            "rule_id": db_rule.rule_id,
            "version": db_rule.version,
            "asset_type": db_rule.asset_type,
            "operator": db_rule.operator,
            "threshold": db_rule.threshold,
            "severity": db_rule.severity
        }))
        return db_rule
    except IntegrityError as e:
        db.rollback()
        logger.error(json.dumps({"event": "Database error", "operation": "create_rule", "error_message": str(e)}))
        raise HTTPException(status_code=409, detail="Rule with this rule_id already exists")
    except Exception as e:
        db.rollback()
        logger.error(json.dumps({"event": "Database error", "operation": "create_rule", "error_message": str(e)}))
        raise HTTPException(status_code=500, detail="An unexpected database error occurred")

def get_rules(db: Session, asset_type: Optional[str] = None, active: Optional[bool] = None):
    """
    Retrieve a list of current active rules.
    """
    try:
        query = db.query(Rule).filter(Rule.effective_to.is_(None))
        if asset_type is not None:
            query = query.filter(Rule.asset_type == asset_type)
        if active is not None:
            query = query.filter(Rule.active == active)
        return query.all()
    except Exception as e:
        logger.error(json.dumps({"event": "Database error", "operation": "get_rules", "error_message": str(e)}))
        raise HTTPException(status_code=500, detail="An unexpected database error occurred")

def get_rule_by_id(db: Session, identifier: str, include_archived: bool = False):
    """
    Retrieve a specific rule by its integer ID or string rule_id.
    By default, returns only the current active version.
    """
    try:
        query = db.query(Rule)
        if identifier.isdigit():
            query = query.filter(Rule.id == int(identifier))
        else:
            query = query.filter(Rule.rule_id == identifier)
            
        if not include_archived:
            query = query.filter(Rule.effective_to.is_(None), Rule.active == True)
            
        rule = query.first()
    except Exception as e:
        logger.error(json.dumps({"event": "Database error", "operation": "get_rule_by_id", "error_message": str(e)}))
        raise HTTPException(status_code=500, detail="An unexpected database error occurred")
        
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule {identifier} not found")
    return rule

def get_rule_versions(db: Session, identifier: str):
    """
    Retrieve all historical versions of a rule, ordered descending by version.
    """
    # First ensure it exists by checking any version
    get_rule_by_id(db, identifier, include_archived=True)
    
    rule_id_str = identifier if not identifier.isdigit() else get_rule_by_id(db, identifier, include_archived=True).rule_id
    
    try:
        versions = db.query(Rule).filter(
            Rule.rule_id == rule_id_str
        ).order_by(Rule.version.desc()).all()
        return versions
    except Exception as e:
        logger.error(json.dumps({"event": "Database error", "operation": "get_rule_versions", "error_message": str(e)}))
        raise HTTPException(status_code=500, detail="An unexpected database error occurred")

def get_rule_version(db: Session, identifier: str, version: int):
    """
    Retrieve a specific historical version of a rule.
    """
    rule_id_str = identifier if not identifier.isdigit() else get_rule_by_id(db, identifier, include_archived=True).rule_id
    
    try:
        rule = db.query(Rule).filter(
            Rule.rule_id == rule_id_str,
            Rule.version == version
        ).first()
    except Exception as e:
        logger.error(json.dumps({"event": "Database error", "operation": "get_rule_version", "error_message": str(e)}))
        raise HTTPException(status_code=500, detail="An unexpected database error occurred")
        
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule {identifier} version {version} not found")
    return rule

def update_rule(db: Session, identifier: str, rule_in: RuleUpdate):
    """
    Partially update an existing rule by archiving the old and creating a new version.
    """
    db_rule = get_rule_by_id(db, identifier)
    
    if not db_rule.active:
        raise HTTPException(status_code=400, detail="Cannot update a deleted rule")
        
    now = datetime.now(timezone.utc)
    
    # 1. Archive the current rule
    db_rule.effective_to = now
    
    # 2. Build the new rule
    new_rule_data = {
        "rule_id": db_rule.rule_id,
        "version": db_rule.version + 1,
        "asset_type": db_rule.asset_type,
        "parameter": db_rule.parameter,
        "operator": db_rule.operator,
        "threshold": db_rule.threshold,
        "unit": db_rule.unit,
        "severity": db_rule.severity,
        "standard": db_rule.standard,
        "section": db_rule.section,
        "active": True,
        "effective_from": now,
        "effective_to": None
    }
    
    update_data = rule_in.model_dump(exclude_unset=True)
    changed_fields = list(update_data.keys())
    for key, value in update_data.items():
        new_rule_data[key] = value
        
    new_rule = Rule(**new_rule_data)
        
    try:
        db.add(new_rule)
        db.commit()
        db.refresh(new_rule)
        logger.info(json.dumps({
            "event": "Rule updated (versioned)",
            "rule_id": new_rule.rule_id,
            "new_version": new_rule.version,
            "changed_fields": changed_fields
        }))
        return new_rule
    except Exception as e:
        db.rollback()
        logger.error(json.dumps({"event": "Database error", "operation": "update_rule", "error_message": str(e)}))
        raise HTTPException(status_code=500, detail="An unexpected database error occurred")

def delete_rule(db: Session, identifier: str):
    """
    Soft delete a rule by creating a new version with active=False.
    """
    db_rule = get_rule_by_id(db, identifier)
    
    if not db_rule.active:
        return db_rule # already deleted
        
    now = datetime.now(timezone.utc)
    
    # 1. Archive the current rule
    db_rule.effective_to = now
    
    # 2. Create the tombstone version
    tombstone = Rule(
        rule_id=db_rule.rule_id,
        version=db_rule.version + 1,
        asset_type=db_rule.asset_type,
        parameter=db_rule.parameter,
        operator=db_rule.operator,
        threshold=db_rule.threshold,
        unit=db_rule.unit,
        severity=db_rule.severity,
        standard=db_rule.standard,
        section=db_rule.section,
        active=False,
        effective_from=now,
        effective_to=None
    )
    
    try:
        db.add(tombstone)
        db.commit()
        db.refresh(tombstone)
        logger.info(json.dumps({
            "event": "Rule deleted (versioned)",
            "rule_id": tombstone.rule_id,
            "new_version": tombstone.version
        }))
        return tombstone
    except Exception as e:
        db.rollback()
        logger.error(json.dumps({"event": "Database error", "operation": "delete_rule", "error_message": str(e)}))
        raise HTTPException(status_code=500, detail="An unexpected database error occurred")
