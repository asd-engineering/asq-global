"""
backend.apps.order.chat.created_chat
"""

from datetime import datetime
from typing import Optional, List, Any, Dict

from buildpg import funcs, clauses, V, RawDangerous, S
from stream_chat import StreamChatAsync

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking_account.types import BookingAccountRelationTypes
from backend.apps.chat.models import ChatModel
from backend.apps.chat.stores.protocols import (
    ChatProtocol,
    SyncedChatPartiesProtocol,
)
from backend.apps.chat.types import ChatType
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedChat(Flowable, SQLReadingMixin):
    """
    ExtractedSpaceIdProtocol |
    ExtractedVenueIdProtocol |
    ExtractedBookingIdProtocol |
    SyncedChatPartiesProtocol |
    DBConnectedProtocol |
    ChatProtocol -> ( CreatedChat ) -> ChatProtocol
    """

    SQL_FILE_PATH: str = 'apps/chat/queries/created_chat.sql'

    # Inputs
    _chat_protocol: ChatProtocol
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol
    _synced_chat_parties: SyncedChatPartiesProtocol

    async def output(self) -> ChatProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account: AccountModel = self._request.get('account')
        chat_user_id = account.chat_user_id

        if (
            self._chat_protocol.chat_record is not None
            and not settings.CHAT_DISABLED
        ):
            chat = self._chat_protocol.chat_record
            async with StreamChatAsync(
                api_key=settings.STREAM_API_KEY,
                api_secret=settings.STREAM_API_SECRET,
            ) as chat_client:
                channel = chat_client.channel(
                    channel_type=chat.chat_type.lower(),
                    channel_id=chat.channel_id,
                )
                await channel.add_members(self._synced_chat_parties.user_ids)
                await channel.show(chat_user_id)
                await channel.send_event({'type': 'visible'}, chat_user_id)
            return self._chat_protocol

        entity_id = (
            self._extracted_booking_id.booking_id
            or self._extracted_space_id.space_id
            or self._extracted_venue_id.venue_id
        )
        chat_type = self._define_chat_type(
            self._extracted_space_id.space_id,
            self._extracted_venue_id.venue_id,
            self._extracted_booking_id.booking_id,
        )

        self._validate(chat_type=chat_type)
        sql_values = self._prepare_sql_values(
            entity_id=entity_id, chat_type=chat_type
        )

        try:
            record = await self.run_query('fetchrow_b', **sql_values)
            is_new_chat = not bool(record['ts_updated'])
            chat = ChatModel(**record)
            space_name = record.get('space_name')
            venue_name = record.get('venue_name')
            booking_date = record.get('booking_date')
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': account.account_id,
                    'chat_type': chat_type,
                    'chat_user_id': chat_user_id,
                },
            ) from exc
        else:
            await self._create_channel(
                chat=chat,
                space_name=space_name,
                venue_name=venue_name,
                booking_date=booking_date,
                chat_user_id=str(chat_user_id),
                chat_user_ids=self._synced_chat_parties.user_ids,
                is_new_chat=is_new_chat,
            )
            return ChatProtocol(chat_record=chat)

    def _prepare_sql_values(
        self, entity_id: int, chat_type: str
    ) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        is_support_chat = not any(
            [
                self._extracted_booking_id.booking_id,
                self._extracted_space_id.space_id,
                self._extracted_venue_id.venue_id,
            ]
        )

        if is_support_chat:
            account_id = funcs.cast(account.account_id, 'int')
        else:
            # TODO: Does this work in support chat when vendor starts a chat?
            account_id = (
                funcs.cast(account.account_id, 'int')
                if account.account_state == UserRoleStates.BOOKER.value
                else clauses.Select(V('rba.account_id'))
                + clauses.From(S(RawDangerous('rel_booking_account as rba')))
                + clauses.Where(
                    funcs.AND(
                        (V('rba.booking_id') == entity_id),
                        (
                            V('rba.relation_type')
                            == BookingAccountRelationTypes.BOOKER.value
                        ),
                    )
                )
            )
        chat_type = funcs.cast(chat_type, 'chattypes')
        chat_user_id = funcs.cast(account.chat_user_id, 'uuid')
        entity_id = funcs.cast(entity_id, 'int')
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'account_id': account_id,
            'chat_type': chat_type,
            'chat_user_id': chat_user_id,
            'entity_id': entity_id,
            'timezone': timezone,
        }

    def _validate(self, chat_type: str):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')

        # Set the `account_id` value if the current user's account state is `BOOKER`.
        # Otherwise, get the `account_id` from the related order table.
        # Note! Order table can be used only for booking chat
        if (
            account.account_state == UserRoleStates.VENDOR.value
            and chat_type
            in (
                ChatType.SPACE.value,
                ChatType.VENUE.value,
            )
        ):
            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='chat.vendor_cant_start',
                error_text="Account with state `VENDOR` isn't allowed to initialize location based chats",
                error_meta={
                    'account_state': account.account_state,
                    'account_id': account.account_id,
                },
            )

    @staticmethod
    def _define_chat_type(
        space_id: Optional[int],
        venue_id: Optional[int],
        booking_id: Optional[int],
    ) -> str:
        """
        Define chat type depending on the input.
        """

        if booking_id:
            return ChatType.BOOKING.value
        elif space_id:
            return ChatType.SPACE.value
        elif venue_id:
            return ChatType.VENUE.value
        else:
            return ChatType.SUPPORT.value

    async def _create_channel(
        self,
        chat: ChatModel,
        space_name: Optional[str],
        venue_name: Optional[str],
        booking_date: Optional[datetime],
        chat_user_id: str,
        chat_user_ids: List[str],
        is_new_chat: bool,
    ) -> None:
        """
        Create chat channel.
        """

        # create chat channel
        if chat.chat_type == ChatType.BOOKING.value:
            subject = f'{chat.chat_type.title()} ID {chat.entity_id}'
            if booking_date:
                booking_date = f'{booking_date:%Y-%m-%d %H:%M}'
        elif chat.chat_type == ChatType.SPACE.value:
            subject = space_name
        elif chat.chat_type == ChatType.VENUE.value:
            subject = venue_name
        else:
            subject = 'Support chat'

        if not settings.CHAT_DISABLED:
            try:
                async with StreamChatAsync(
                    api_key=settings.STREAM_API_KEY,
                    api_secret=settings.STREAM_API_SECRET,
                ) as chat_client:
                    channel = chat_client.channel(
                        channel_type=chat.chat_type.lower(),
                        channel_id=chat.channel_id,
                        data={
                            'name': subject,
                            'is_support': chat.chat_type
                            == ChatType.SUPPORT.value,
                            'members': chat_user_ids,
                            'booking': {
                                'booking_id': chat.entity_id,
                                'booking_date': booking_date,
                                'venue_name': venue_name,
                            }
                            if chat.chat_type == ChatType.BOOKING.value
                            else None,
                            'space': {
                                'space_id': chat.entity_id,
                                'space_name': space_name,
                                'venue_name': venue_name,
                            }
                            if chat.chat_type == ChatType.SPACE.value
                            else None,
                            'venue': {
                                'venue_id': chat.entity_id,
                                'venue_name': venue_name,
                            }
                            if chat.chat_type == ChatType.VENUE.value
                            else None,
                        },
                    )

                    # in case the channel was created before and the user is calling it again
                    # all hidden channels must become visible for the user and
                    # also the channel participants list must be updated
                    await channel.create(user_id=chat_user_id)

                    if not is_new_chat:
                        await channel.add_members(chat_user_ids)
                        await channel.show(chat_user_id)
                        await channel.send_event(
                            {'type': 'visible'}, chat_user_id
                        )
            except Exception as exc:
                logger.error(str(exc))
                raise exceptions.FailedServiceCallError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
