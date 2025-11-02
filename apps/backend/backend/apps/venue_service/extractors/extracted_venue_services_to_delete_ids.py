"""
backend.apps.venue_service.extractors.extracted_venue_services_to_delete_ids
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServicesToDeleteIdsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedVenueServicesToDeleteIds(Flowable):
    """
    IntroProtocol -> ( ExtractedVenueServicesToDeleteIds ) ->
        ExtractedVenueServicesToDeleteIdsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedVenueServicesToDeleteIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        venue_service_to_delete_ids = fields.get(
            'venue_services_to_delete_ids', []
        )

        return ExtractedVenueServicesToDeleteIdsProtocol(
            venue_services_to_delete_ids=venue_service_to_delete_ids
        )
