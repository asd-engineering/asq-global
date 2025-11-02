"""
backend.apps.account_organisation.models
"""

from pydantic import BaseModel, PositiveInt


class AccountOrganisationRoleModel(BaseModel):
    """
    Account organisation role validation model
    """

    account_id: PositiveInt
    organisation_id: PositiveInt
    role_id: PositiveInt
