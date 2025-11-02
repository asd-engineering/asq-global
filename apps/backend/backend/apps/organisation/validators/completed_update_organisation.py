"""
backend.apps.organisation.validators.completed_update_organisation
"""

from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.reflow import Flowable


class CompletedUpdateOrganisation(Flowable):
    """
    OrganisationProtocol -> (
        CompletedUpdateOrganisation
    ) -> OrganisationProtocol
    """

    # Inputs
    _organisation: OrganisationProtocol

    async def output(self) -> OrganisationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        organisation_record = self._organisation.organisation
        return OrganisationProtocol(organisation=organisation_record)
