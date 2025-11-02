"""
backend.apps.team.extractors.extracted_email
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.team.extractors.protocols import ExtractedEmailProtocol
from backend.reflow import Flowable


class ExtractedEmail(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedEmail
    ) -> ExtractedEmailProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedEmailProtocol:
        """
        Producing strongly typed output for other step-components
        """
        request = self._graph_intro.request
        email = request.get('email')
        return ExtractedEmailProtocol(email=email)
