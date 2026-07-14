from pydantic import BaseModel, Field
from typing import List, Optional, Union
from src.models.rule import AssetType, Operator, Severity
from datetime import datetime

class EvidenceRecord(BaseModel):
    """Pydantic model representing an evidence record."""
    rule_id: str
    parameter: str
    observed: Optional[Union[float, int]] = None
    threshold: Optional[Union[float, int, List[Union[float, int]]]] = None
    operator: Optional[Operator] = None
    unit: Optional[str] = None
    severity: Optional[Severity] = None
    verdict: str  # PASSED, VIOLATED, UNKNOWN
    standard: Optional[str] = None
    section: Optional[str] = None
    explanation: str
    evaluated_at: datetime

class DomainScore(BaseModel):
    """Pydantic model representing a domain score."""
    domain: str
    score: int
    violated_rules: int

class ValidationResponse(BaseModel):
    """Pydantic model representing the response from the validation engine."""
    asset_type: AssetType
    asset_id: Optional[str] = None
    decision: str
    overall_score: int
    domain_scores: List[DomainScore]
    evidence: List[EvidenceRecord]
    validated_at: datetime
