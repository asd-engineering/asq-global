"""
backend.apps.order.chat.specific_chat
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.chat.models import ChatModel
from backend.apps.chat.stores.protocols import ChatProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificBookingChat(Flowable, SQLReadingMixin):
    """
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> ( SpecificBookingChat ) -> ChatProtocol
    """

    SQL_FILE_PATH: str = 'apps/chat/queries/get_booking_chat.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol

    async def output(self) -> ChatProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_booking_id.booking_id:
            return ChatProtocol(chat_record=None)

        sql_values = self._prepare_sql_values()
        error_payload = sql_values.pop('error_payload')

        try:
            chat = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    error_payload['key']: error_payload['value'],
                    'booking_id': self._extracted_booking_id.booking_id,
                },
            ) from exc
        else:
            return ChatProtocol(
                chat_record=ChatModel(**chat) if chat else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        account_id = funcs.cast(account.account_id, 'int')
        booking_id = funcs.cast(self._extracted_booking_id.booking_id, 'int')

        return {
            'error_payload': {
                'key': 'account_id',
                'value': account.account_id,
            },
            'account_id': account_id,
            'booking_id': booking_id,
        }
