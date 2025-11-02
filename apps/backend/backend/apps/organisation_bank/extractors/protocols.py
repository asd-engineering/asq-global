"""
backend.apps.organisation_bank.extractors.protocols
"""

from pydantic.dataclasses import dataclass

from backend.apps.base.validators.annotated_validators import (
    SanitizedStr,
    ToValidIBAN,
)


@dataclass
class ExtractedOrganisationBankFieldsProtocol:
    """
    Step-component output type
    """

    bank_ascription: SanitizedStr
    iban: ToValidIBAN
