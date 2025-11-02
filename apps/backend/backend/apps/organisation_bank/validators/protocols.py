"""
backend.apps.organisation_bank.validators.protocols
"""

from pydantic.dataclasses import dataclass


@dataclass
class ValidatedOrganisationBankFieldsProtocol:
    """
    Step-component output data type
    """

    bank_ascription: str
    iban: str


@dataclass
class ValidatedPreviousRequestProtocol:
    """
    Step-component output data type
    """

    is_exist: bool
