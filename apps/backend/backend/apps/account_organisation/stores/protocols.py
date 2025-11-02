"""
backend.apps.account_organisation.stores.protocol
"""

from pydantic.dataclasses import dataclass

from backend.apps.account_organisation.models import (
    AccountOrganisationRoleModel,
)
from backend.apps.base.config import ArbitraryValidationConfig


@dataclass(config=ArbitraryValidationConfig)
class AccountOrganisationRoleProtocol:
    """
    Step-component output type
    """

    account_organisation_role: AccountOrganisationRoleModel
