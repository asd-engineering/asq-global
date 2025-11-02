"""
backend.apps.venue_service.extractors.extracted_venue_services
"""

from typing import Union

from backend.apps.base.protocols import IntroProtocol
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServicesToCreateProtocol,
    ExtractedVenueServicesToUpdateProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedVenueServices(Flowable):
    """
    IntroProtocol -> (
        ExtractedVenueServices
    ) -> ExtractedVenueServicesToUpdateProtocol | ExtractedVenueServicesToCreateProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(
        self,
    ) -> Union[
        ExtractedVenueServicesToCreateProtocol,
        ExtractedVenueServicesToUpdateProtocol,
    ]:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
            venue_services = fields.get('venue_services', [])

            is_partial = self._intro.request.method == 'PATCH'
        except AttributeError as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if is_partial:
                return ExtractedVenueServicesToUpdateProtocol(
                    venue_service_fields=venue_services
                )
            else:
                return ExtractedVenueServicesToCreateProtocol(
                    venue_service_fields=venue_services
                )
