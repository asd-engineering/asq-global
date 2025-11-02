"""
backend.apps.location.extractors.extracted_location_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedLocationIdProtocol,
)
from backend.reflow import Flowable


class ExtractedLocationId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedLocationId ) -> ExtractedLocationIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedLocationIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        location_id = (
            request.get('seo_entity_id')
            or context.get('seo_entity_id')
            or request.get('input', {}).get('seo_entity_id')
        )

        return ExtractedLocationIdProtocol(location_id=location_id)
