"""
backend.apps.role.stores.protocol
"""

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.role.models import RoleModel


@dataclass(config=ArbitraryValidationConfig)
class RoleProtocol:
    """
    Step-component output type
    """

    role: RoleModel
