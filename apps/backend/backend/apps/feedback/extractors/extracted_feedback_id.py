"""
backend.apps.feedback.extractors.extracted_feedback_id
"""

from backend.apps.feedback.extractors.protocols import (
    ExtractedFeedbackIdProtocol,
)
from backend.reflow import Flowable
from backend.apps.base.protocols import GraphIntroProtocol


class ExtractedFeedbackId(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedFeedbackId
    ) -> ExtractedFeedbackIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedFeedbackIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        feedback_id = request.get('feedback_id') or context.get('feedback_id')

        return ExtractedFeedbackIdProtocol(feedback_id=feedback_id)
