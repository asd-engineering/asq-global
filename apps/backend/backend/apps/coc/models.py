"""
backend.apps.coc.models
"""

from typing import Optional, Any, Dict

from pydantic import BaseModel, PositiveInt

from backend.apps.base.validators.annotated_validators import (
    IntToStr,
)


class CompanyModel(BaseModel):
    """
    Pydantic validation model for KvK company
    """

    legal_name: str
    coc_number: IntToStr
    vat_number: Optional[str] = None
    address: Optional[str] = None


class CoCModel(BaseModel):
    """
    CoC model
    """

    coc_id: PositiveInt
    coc: IntToStr
    coc_json: Dict[str, Any]
    last_check: Optional[Any] = None
