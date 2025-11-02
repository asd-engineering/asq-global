"""
backend.apps.booking.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.chat.stores.protocols import ChatMessageProtocol
from backend.reflow import Flowable


class Updated(Flowable):
    """
    BookingProtocol |
    ChatMessageProtocol -> ( Updated ) -> GraphOutroProtocol
    """

    # Inputs
    _updated_booking: BookingProtocol
    _chat_message: ChatMessageProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._updated_booking.booking.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
