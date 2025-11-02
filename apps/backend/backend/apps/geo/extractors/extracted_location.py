"""
backend.apps.geo.extractors.extracted_location
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.geo.extractors.protocols import ExtractedLocationProtocol
from backend.reflow import Flowable


class ExtractedLocation(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedLocation ) -> ExtractedLocationProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedLocationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        location = (
            request.get('location')
            or context.get('location')
            or request.get('input', {}).get('location')
        )

        return ExtractedLocationProtocol(location=location)
