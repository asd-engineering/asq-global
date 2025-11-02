"""
backend.apps.team.extractors.extracted_emails
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.team.extractors.protocols import ExtractedEmailsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedEmails(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedEmails
    ) -> ExtractedEmailsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedEmailsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        emails = request.get('emails')

        if request.get('emails'):
            return ExtractedEmailsProtocol(emails=emails)

        raise exceptions.JsonBadRequest(
            error_type=exceptions.ErrorTypes.VALIDATION,
            entity='team',
            error_text='Invitation email list is empty',
        )
