"""
backend.apps.geo.extractors.extracted_geo_id_
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.geo.extractors.protocols import ExtractedGeoIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedGeoId_(Flowable):
    """
    IntroProtocol -> ( ExtractedGeoId_ ) -> ExtractedGeoIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedGeoIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if geo_id := self._intro.request.match_info.get('geo_id'):
            return ExtractedGeoIdProtocol(geo_id=geo_id)

        raise exceptions.JsonBadRequest(
            error_type=exceptions.ErrorTypes.VALIDATION,
            entity=self.__class__.__name__,
            error_text='geo_id is missing in URL query',
        )
