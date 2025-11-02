"""
backend.apps.organisation_reliability_rating.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.reflow import Flowable


class Read(Flowable):
    """
    OrganisationRatingProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _organisation_rating: OrganisationRatingProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = (
            self._organisation_rating.rating.model_dump()
            if self._organisation_rating.rating
            else {}
        )
        return GraphOutroProtocol(response=response, is_ready=True)
