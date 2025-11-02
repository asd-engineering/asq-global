"""
backend.apps.booking_account.signals.created_payer
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.chat.stores.protocols import (
    CreatedChatTokensProtocol,
    UpdatedChatParticipantsProtocol,
)
from backend.reflow import Flowable


class CreatedPayer(Flowable):
    """
    BookingAccountProtocol |
    CreatedChatTokensProtocol |
    UpdatedChatParticipantsProtocol ->
        ( CreatedPayer ) -> GraphOutroProtocol
    """

    # Inputs
    _booking_account: BookingAccountProtocol
    _created_chat_tokens: CreatedChatTokensProtocol
    _updated_chat_participants: UpdatedChatParticipantsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._booking_account.payer.model_dump()

        return GraphOutroProtocol(response=response, is_ready=True)
