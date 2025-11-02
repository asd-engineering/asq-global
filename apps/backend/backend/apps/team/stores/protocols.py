"""
backend.apps.team.stores.protocols
"""

from typing import List

from pydantic import EmailStr
from pydantic.dataclasses import dataclass

from backend.apps.account.models import AccountModel
from backend.apps.base.config import ArbitraryValidationConfig


@dataclass(config=ArbitraryValidationConfig)
class InvitedAccountsProtocol:
    """
    Step-component output data type
    """

    existing_accounts: List[AccountModel]
    new_accounts: List[EmailStr]


@dataclass(config=ArbitraryValidationConfig)
class CreatedTeamMemberAccountsProtocol:
    """
    Step-component output data type
    """

    existing_accounts: List[AccountModel]
    new_accounts: List[AccountModel]
