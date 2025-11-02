"""
backend.apps.location.extractors.extracted_seo_entity_type
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedSeoEntityTypeProtocol,
)
from backend.reflow import Flowable


class ExtractedSeoEntityType(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSeoEntityType ) -> ExtractedSeoEntityTypeProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSeoEntityTypeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        entity_type = (
            request.get('entity_type')
            or context.get('entity_type')
            or request.get('input', {}).get('entity_type')
        )
        show_all = (
            request.get('show_all')
            or context.get('show_all')
            or request.get('input', {}).get('show_all')
        )

        return ExtractedSeoEntityTypeProtocol(
            seo_entity_type=entity_type, show_all=show_all
        )
