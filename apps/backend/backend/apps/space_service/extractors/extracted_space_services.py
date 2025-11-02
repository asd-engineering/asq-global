"""
backend.apps.space_service.extractors.extracted_space_services
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space_service.extractors.protocols import (
    ExtractedSpaceServicesToCreateProtocol,
)
from backend.reflow import Flowable


class ExtractedSpaceServices(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSpaceServices ) ->
        ExtractedSpaceServicesToCreateProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpaceServicesToCreateProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = self._graph_intro.request.get('objects', [])
        return ExtractedSpaceServicesToCreateProtocol(
            space_service_fields=fields
        )
