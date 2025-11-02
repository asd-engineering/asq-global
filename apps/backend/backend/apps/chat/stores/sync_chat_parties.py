"""
backend.apps.chat.stores.sync_chat_parties
"""

from typing import List

from asyncpg import Record
from buildpg import funcs
from pydantic import ValidationError
from stream_chat import StreamChatAsync
from stream_chat.base.exceptions import StreamAPIException

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.main import settings, logger
from backend.apps.chat.stores.protocols import SyncedChatPartiesProtocol
from backend.apps.chat.types import ChatUserRole
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ChatPartiesSynchronizer(Flowable, SQLReadingMixin):
    """
    ExtractedSpaceIdProtocol |
    ExtractedVenueIdProtocol |
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> ( ChatPartiesSynchronizer ) -> SyncedChatPartiesProtocol
    """

    SQL_FILE_PATH: str = ''

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> SyncedChatPartiesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        is_support_chat = not any(
            [
                self._extracted_booking_id.booking_id,
                self._extracted_space_id.space_id,
                self._extracted_venue_id.venue_id,
            ]
        )
        is_booking_chat = (
            self._extracted_booking_id.booking_id is not None
            and all(
                [
                    not self._extracted_space_id.space_id,
                    not self._extracted_venue_id.venue_id,
                ]
            )
        )
        if is_support_chat:
            account_records = await self._configure_support_chat()
        elif is_booking_chat:
            account_records = await self._configure_booking_chat()
        else:
            account_records = await self._configure_location_chat()

        try:
            account_records = [
                AccountModel(**record) for record in account_records
            ]
        except ValidationError as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        # Sync users data with the chat service by providing the user IDs,
        # user names, roles, avatar image links and emails
        # [
        #   {
        #       "id": "b65e0f4cecd043a70204d28ec8bda507d9893603e8896a99e4a10eaecc",
        #       "account_id": "1",
        #       "name": "John Doe",
        #       "account_role": "HOST",
        #       "avatar_link": "https://something.com",
        #       "email": "john.doe@asq.global",
        #       "phone": "+10000000000",
        #   },
        #   {
        #       "id": "b65e0f4cecd043a70204d28ec8bda507d9893603e8896a99e4a10eaecc",
        #       "account_id": "2",
        #       "name": "Billie Jean",
        #       "account_role": "CUSTOMER",
        #       "avatar_link": "https://something.com",
        #       "email": "billie.jean@asq.global",
        #       "phone": "+10000000000",
        #    },
        #   {
        #       "id": "b65e0f4cecd043a70204d28ec8bda507d9893603e8896a99e4a10eaecc",
        #       "account_id": "3",
        #       "name": "Luke Skywalker",
        #       "account_role": "ADMIN",
        #       "avatar_link": "",  # no avatar for user
        #       "email": "luke.skywalker@asq.global",
        #       "phone": "+10000000000"
        #    }
        # ]
        users = [
            {
                'id': account.chat_user_id,
                'account_id': str(account.account_id),
                'name': ' '.join([account.first_name, account.last_name]),
                'account_role': (
                    ChatUserRole.ADMIN.value
                    if is_support_chat
                    else ChatUserRole.HOST.value
                ),
                'avatar_link': account.avatar_image or '',
                'email': account.email,
                'phone': account.phone,
            }
            for account in account_records
        ]
        current_account: AccountModel = self._request.get('account')
        users.append(
            {
                'id': current_account.chat_user_id,
                'account_id': str(current_account.account_id),
                'name': ' '.join(
                    [current_account.first_name, current_account.last_name]
                ),
                'account_role': ChatUserRole.HOST.value
                if current_account.account_state == UserRoleStates.VENDOR.value
                else ChatUserRole.CUSTOMER.value,
                'avatar_link': str(current_account.avatar_image),
                'email': current_account.email,
                'phone': current_account.phone,
            }
        )
        try:
            if not settings.CHAT_DISABLED:
                async with StreamChatAsync(
                    api_key=settings.STREAM_API_KEY,
                    api_secret=settings.STREAM_API_SECRET,
                ) as chat_client:
                    await chat_client.upsert_users(users)
        except StreamAPIException as exc:
            # response parsing error in the chat python cli (can not parse 204 No Content response)
            logger.debug(exc)
        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        user_ids = [str(user.get('id', '')) for user in users]
        return SyncedChatPartiesProtocol(
            user_ids=list(set(user_ids)), are_synced=True
        )

    async def _configure_support_chat(self) -> List[Record]:
        """
        Get support chat participants excluding the current user.

        Support chat participants:
        - current user
        - all the administrator users
        """

        self.SQL_FILE_PATH = (
            'apps/chat/queries/get_support_chat_participants.sql'
        )

        try:
            accounts = await self.run_query('fetch_b')
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return accounts or []

    async def _configure_location_chat(self) -> List[Record]:
        """
        Get space or venue chat participants excluding the current user.

        Chat participants:
        - current user
        - all the location organisation management team
        """

        self.SQL_FILE_PATH = (
            'apps/chat/queries/get_location_chat_participants.sql'
        )

        sql_values = {
            'space_id': funcs.cast(self._extracted_space_id.space_id, 'int'),
            'venue_id': funcs.cast(self._extracted_venue_id.venue_id, 'int'),
        }

        try:
            accounts = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return accounts or []

    async def _configure_booking_chat(self) -> List[Record]:
        """
        Get booking chat participants excluding the current user.

        Booking chat participants.
        - current user
        - all the booking organisation management team (except the current user)
        - booking creator and payer (if exists)
        """

        account: AccountModel = self._request.get('account')
        self.SQL_FILE_PATH = (
            'apps/chat/queries/get_booking_chat_participants.sql'
        )

        sql_values = {
            'booking_id': funcs.cast(
                self._extracted_booking_id.booking_id, 'int'
            ),
            'account_id': funcs.cast(account.account_id, 'int'),
        }

        try:
            accounts = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return accounts or []
