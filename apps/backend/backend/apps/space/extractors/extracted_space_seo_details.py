"""
backend.apps.space.extractors.extracted_space_seo_details
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceSeoProtocol
from backend.reflow import Flowable


class ExtractedSpaceSeoDetails(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSpaceSeoDetails ) -> ExtractedSpaceSeoProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpaceSeoProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        space_seo = request.get('input', {})

        return ExtractedSpaceSeoProtocol(seo=space_seo)
