"""
backend.apps.account.validators.protocols
"""

from pydantic.dataclasses import dataclass

from backend.apps.account.validators.models import AccountUpdateModel


@dataclass
class ValidAccountUpdateFieldsProtocol:
    """
    Step-component output data type
    """

    account_update_fields: AccountUpdateModel
