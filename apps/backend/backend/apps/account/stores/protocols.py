"""
backend.apps.account.stores.protocols
"""

from typing import Any, Dict, List, Optional

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.account.models import AccountModel
from backend.apps.base.config import ArbitraryValidationConfig


@dataclass
class RefreshedAccessTokenProtocol:
    """
    Typify the output data of the step-component
    """

    is_access_token_refreshed: bool
    access_token: str
    refresh_token: str


@dataclass(config=ArbitraryValidationConfig)
class AccountProtocol:
    """
    Typify the output data of the step-component
    """

    account: Optional[AccountModel]


@dataclass(config=ArbitraryValidationConfig)
class AccountsProtocol:
    """
    Typify the output data of the step-component
    """

    accounts: List[AccountModel]


@dataclass
class DeletedAuthTokenProtocol:
    """
    Typify the output data of the step-component
    """

    account_id: PositiveInt
    is_auth_token_deleted: bool


@dataclass
class AuthTokenProtocol:
    """
    Typify the output data of the step-component
    """

    data_for_auth: Dict[str, Any]


@dataclass
class ResentVerificationProtocol:
    """
    Typify the output data of the step-component
    """

    is_verification_resent: bool


@dataclass
class UserDataDeletionProtocol:
    """
    Typify the output data of the step-component
    """

    url: str
    confirmation_code: str
