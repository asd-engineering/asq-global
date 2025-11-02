"""
backend.apps.geo.extractors.extracted_address
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.geo.extractors.protocols import (
    ExtractedPlacesAddressProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedPlacesAddress(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedPlacesAddress ) -> ExtractedPlacesAddressProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedPlacesAddressProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        address = request.get('address')

        try:
            return ExtractedPlacesAddressProtocol(address=address)
        except ValidationError as exc:
            errors = exc.errors()
            for error in errors:
                if 'code_injection' in error.get('msg'):
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.VALIDATION,
                        entity=self.__class__.__name__,
                        error_key='code_injection',
                    ) from exc
                raise exc
