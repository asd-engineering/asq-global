"""
backend.apps.event.signals.unread_notification_signal
"""

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.base.protocols import GraphOutroProtocol
from backend.reflow import Flowable


class UnreadNotificationSignal(Flowable):
    """
    ExtractedAccountIdProtocol -> (
        UnreadNotificationSignal
    ) -> GraphOutroProtocol
    """

    # Inputs
    _extracted_account_id: ExtractedAccountIdProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account_id = self._extracted_account_id.account_id
        response = {'account_id': account_id}

        return GraphOutroProtocol(response=response, is_ready=True)
