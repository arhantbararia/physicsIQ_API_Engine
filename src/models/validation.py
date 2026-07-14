from pydantic import BaseModel
from typing import Dict, Union, Optional
from src.models.rule import AssetType

class ValidationRequest(BaseModel):
    """Pydantic model for incoming validation requests."""
    asset_type: AssetType
    telemetry: Dict[str, Union[float, int]]
    asset_id: Optional[str] = None
