"""
backend.apps.chat.stores.prepared_booking_dispute_message
"""

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingUpdateFieldsProtocol,
)
from backend.apps.booking.validators.protocols import (
    AllowedDisputeOpeningProtocol,
)
from backend.apps.chat.models import ChatMessageModel
from backend.apps.chat.stores.protocols import (
    ChatProtocol,
    ChatMessageProtocol,
)
from backend.apps.chat.types import ChatMessageType
from backend.reflow import Flowable


class PreparedBookingDisputeMessage(Flowable):
    """
    ExtractedBookingUpdateFieldsProtocol |
    ChatProtocol |
    AllowedDisputeOpeningProtocol -> ( PreparedBookingDisputeMessage ) -> ChatMessageProtocol
    """

    # Inputs
    _allowed_dispute: AllowedDisputeOpeningProtocol
    _chat: ChatProtocol
    _extracted_booking_fields: ExtractedBookingUpdateFieldsProtocol

    async def output(self) -> ChatMessageProtocol:
        """
        Producing strongly typed output for other step-components
        """

        chat = self._chat.chat_record
        message = {
            'text': self._extracted_booking_fields.booking_fields.dispute_text,
            'message_type': ChatMessageType.DISPUTE,
        }

        if (
            not chat
            or not self._extracted_booking_fields.booking_fields.dispute_text
            or not self._allowed_dispute.is_dispute_allowed
        ):
            return ChatMessageProtocol(
                chat=chat,
                message=None,
                is_message_sent=False,
            )

        return ChatMessageProtocol(
            chat=chat,
            message=ChatMessageModel(**message),
            is_message_sent=False,
        )
