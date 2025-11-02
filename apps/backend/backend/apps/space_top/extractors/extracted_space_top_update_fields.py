"""
backend.apps.space_top.extractors.extracted_space_top_update_fields
"""

from backend.apps.space_top.extractors.protocols import (
    ExtractedSpaceTopUpdateFieldsProtocol,
)
from backend.reflow import Flowable
from backend.apps.base.protocols import GraphIntroProtocol


class ExtractedSpaceTopUpdateFields(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedSpaceTopUpdateFields
    ) -> ExtractedSpaceTopUpdateFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpaceTopUpdateFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        update_fields = request.get('input', []) or context.get('input', [])

        return ExtractedSpaceTopUpdateFieldsProtocol(
            update_fields=update_fields
        )
