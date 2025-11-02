"""
backend.apps.blog.extractors.extracted_preview
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.blog.extractors.protocols import (
    ExtractedCMSPreviewProtocol,
)
from backend.reflow import Flowable


class ExtractedCMSPreview(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedCMSPreview
    ) -> ExtractedCMSPreviewProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCMSPreviewProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        preview = (
            request.get('preview', False)
            or context.get('preview', False)
            or request.get('input', {}).get('preview', False)
        )
        return ExtractedCMSPreviewProtocol(preview=preview)
