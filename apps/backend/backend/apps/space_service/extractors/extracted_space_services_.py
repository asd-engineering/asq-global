"""
backend.apps.space_service.extractors.extracted_space_services_
"""

from typing import Union

from backend.apps.base.protocols import IntroProtocol
from backend.apps.space_service.extractors.protocols import (
    ExtractedSpaceServicesToCreateProtocol,
    ExtractedSpaceServicesToUpdateProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSpaceServices_(Flowable):
    """
    IntroProtocol -> (
        ExtractedSpaceServices_
    ) -> ExtractedSpaceServicesToCreateProtocol | ExtractedSpaceServicesToUpdateProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(
        self,
    ) -> Union[
        ExtractedSpaceServicesToCreateProtocol,
        ExtractedSpaceServicesToUpdateProtocol,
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
                return ExtractedSpaceServicesToUpdateProtocol(
                    space_service_fields=venue_services
                )
            else:
                return ExtractedSpaceServicesToCreateProtocol(
                    space_service_fields=venue_services
                )
