"""
backend.apps.system_service.extractors.extracted_system_service_id
"""

from backend.reflow import Flowable
from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.system_service.extractors.protocols import (
    ExtractedSystemServiceIdProtocol,
)


class ExtractedSystemServiceId(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedSystemServiceId
    ) -> ExtractedSystemServiceIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSystemServiceIdProtocol:
        """
        Producing strongly typed output for other step-components
        """
        request = self._graph_intro.request
        context = self._graph_intro.context

        system_service_id = request.get('system_service_id') or context.get(
            'system_service_id'
        )

        return ExtractedSystemServiceIdProtocol(
            system_service_id=system_service_id
        )
