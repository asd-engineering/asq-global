"""
backend.apps.location.extractors.extracted_city_seo_details
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedCitySeoProtocol,
)
from backend.reflow import Flowable


class ExtractedCitySeoDetails(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedCitySeoDetails ) -> ExtractedCitySeoProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCitySeoProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        city_seo = request.get('input', {})

        return ExtractedCitySeoProtocol(seo=city_seo)
