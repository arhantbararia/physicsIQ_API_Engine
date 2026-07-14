from enum import Enum
from typing import Optional, Union, List, Any
from pydantic import BaseModel, Field, model_validator
from datetime import datetime

class AssetType(str, Enum):
    """Enumeration of supported asset types for physics rules."""
    UPS = "UPS"
    CRAC = "CRAC"
    CHILLER = "CHILLER"
    PDU = "PDU"
    GENERATOR = "GENERATOR"
    TRANSFORMER = "TRANSFORMER"
    BATTERY = "BATTERY"
    COOLING_TOWER = "COOLING_TOWER"
    AHU = "AHU"
    PUMP = "PUMP"

class Operator(str, Enum):
    """Enumeration of deterministic comparison operators."""
    LT = "LT"
    GT = "GT"
    LTE = "LTE"
    GTE = "GTE"
    EQ = "EQ"
    BETWEEN = "BETWEEN"

class Severity(str, Enum):
    """Enumeration of rule violation severities."""
    critical = "critical"
    warning = "warning"
    info = "info"

class RuleBase(BaseModel):
    """Base Pydantic model for physics rule properties."""
    parameter: str = Field(..., max_length=128)
    operator: Operator
    threshold: Union[float, int, List[Union[float, int]]]
    unit: Optional[str] = Field(None, max_length=32)
    severity: Severity = Severity.warning
    standard: Optional[str] = Field(None, max_length=64)
    section: Optional[str] = Field(None, max_length=32)
    active: bool = True

    @model_validator(mode='after')
    def validate_threshold_based_on_operator(self) -> 'RuleBase':
        if self.operator == Operator.BETWEEN:
            if not isinstance(self.threshold, list) or len(self.threshold) != 2:
                raise ValueError("Threshold must be a 2-element list for BETWEEN operator")
        else:
            if isinstance(self.threshold, list):
                raise ValueError("Threshold must be a single numeric value for non-BETWEEN operators")
        return self

class RuleCreate(RuleBase):
    """Pydantic model for rule creation requests."""
    rule_id: str = Field(..., max_length=128, pattern=r"^[a-z0-9-]+$")
    asset_type: AssetType

class RuleUpdate(BaseModel):
    """Pydantic model for partial rule updates."""
    model_config = {'extra': 'forbid'}

    parameter: Optional[str] = Field(None, max_length=128)
    operator: Optional[Operator] = None
    threshold: Optional[Union[float, int, List[Union[float, int]]]] = None
    unit: Optional[str] = Field(None, max_length=32)
    severity: Optional[Severity] = None
    standard: Optional[str] = Field(None, max_length=64)
    section: Optional[str] = Field(None, max_length=32)
    active: Optional[bool] = None

    @model_validator(mode='after')
    def validate_threshold_based_on_operator(self) -> 'RuleUpdate':
        if self.operator and self.threshold is not None:
            if self.operator == Operator.BETWEEN:
                if not isinstance(self.threshold, list) or len(self.threshold) != 2:
                    raise ValueError("Threshold must be a 2-element list for BETWEEN operator")
            else:
                if isinstance(self.threshold, list):
                    raise ValueError("Threshold must be a single numeric value for non-BETWEEN operators")
        return self

class RuleResponse(RuleBase):
    """Pydantic model representing a Rule returned to the client."""
    id: int
    rule_id: str
    asset_type: AssetType
    version: int
    effective_from: datetime
    effective_to: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
