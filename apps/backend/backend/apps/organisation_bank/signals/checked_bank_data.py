"""
backend.apps.organisation_bank.signals.checked_bank_data
"""

from backend.apps.organisation_bank.stores.protocols import (
    SpecificOrganisationBankDataProtocol,
)
from backend.reflow import Flowable
from backend.apps.base.protocols import GraphOutroProtocol


class CheckedBankData(Flowable):
    """
    SpecificOrganisationBankDataProtocol -> (
    CheckedBankData
    ) -> GraphOutroProtocol
    """

    # Inputs
    _specific_organisation_bank_data: SpecificOrganisationBankDataProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            organisation_bank_info := self._specific_organisation_bank_data.organisation_bank_info
        ):
            response = organisation_bank_info.model_dump()
        else:
            response = {}

        return GraphOutroProtocol(response=response, is_ready=True)
