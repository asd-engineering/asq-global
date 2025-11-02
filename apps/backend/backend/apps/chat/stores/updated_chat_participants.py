"""
backend.apps.chat.stores.updated_chat_participants
"""

from buildpg import funcs
from stream_chat import StreamChatAsync

from backend.apps.account.stores.protocols import AccountsProtocol
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.chat.models import ChatModel
from backend.apps.chat.stores.protocols import (
    UpdatedChatParticipantsProtocol,
    CreatedChatTokensProtocol,
)
from backend.apps.chat.types import ChatUserRole
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedChatParticipants(Flowable, SQLReadingMixin):
    """
    AccountsProtocol |
    BookingAccountProtocol |
    CreatedChatTokensProtocol |
    DBConnectedProtocol -> ( UpdatedChatParticipants ) -> UpdatedChatParticipantsProtocol
    """

    SQL_FILE_PATH: str = ''

    # Inputs
    _accounts: AccountsProtocol
    _booking_account: BookingAccountProtocol
    _created_chat_tokens: CreatedChatTokensProtocol
    _db_connected: DBConnectedProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output.
        Can be ready if any of 2 conditions are met:
        - team member added (AccountsProtocol);
        - payer added (BookingAccountProtocol & CreatedChatTokensProtocol);
        """

        return hasattr(self, '_db_connected') and (
            hasattr(self, '_accounts')
            or (
                hasattr(self, '_booking_account')
                and hasattr(self, '_created_chat_tokens')
            )
        )

    async def output(self) -> UpdatedChatParticipantsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        team_member_added = hasattr(self, '_accounts') and not hasattr(
            self, '_booking_account'
        )
        booking_payer_added = hasattr(
            self, '_booking_account'
        ) and not hasattr(self, '_accounts')

        if team_member_added:
            accounts = self._accounts.accounts
            self.SQL_FILE_PATH = 'apps/chat/queries/get_organisation_chats.sql'
            chat_role = ChatUserRole.HOST.value
        elif booking_payer_added:
            accounts = [self._booking_account.payer]
            self.SQL_FILE_PATH = 'apps/chat/queries/get_booking_chats.sql'
            chat_role = ChatUserRole.CUSTOMER.value
        else:
            return UpdatedChatParticipantsProtocol(are_updated=False)

        if not accounts:
            return UpdatedChatParticipantsProtocol(are_updated=False)

        for account in accounts:
            sql_values = {
                'account_id': funcs.cast(account.account_id, 'int'),
            }

            # get all the organisation channels
            try:
                chats = await self.run_query('fetch_b', **sql_values)
            except Exception as exc:
                raise exceptions.RecordReadingError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                    error_meta={
                        'account_id': account.account_id,
                    },
                ) from exc

            if not chats:
                return UpdatedChatParticipantsProtocol(are_updated=False)

            if not settings.CHAT_DISABLED:
                try:
                    async with StreamChatAsync(
                        api_key=settings.STREAM_API_KEY,
                        api_secret=settings.STREAM_API_SECRET,
                    ) as chat_client:
                        # add user details to Chat API
                        user_data = {
                            'id': account.chat_user_id,
                            'account_id': str(account.account_id),
                            'name': ' '.join(
                                [account.first_name, account.last_name]
                            ),
                            'account_role': chat_role,
                            'avatar_link': account.avatar_image or '',
                            'email': account.email,
                            'phone': account.phone,
                        }
                        await chat_client.upsert_user(user_data)

                        chats = [ChatModel(**chat) for chat in chats]

                        for chat in chats:
                            # get channel object
                            channel = chat_client.channel(
                                channel_type=chat.chat_type.lower(),
                                channel_id=chat.channel_id,
                            )
                            # add user to the channel members
                            await channel.add_members([account.chat_user_id])
                except Exception as exc:
                    logger.error(str(exc))
                    raise exceptions.FailedServiceCallError(
                        error_type=exceptions.ErrorTypes.SYSTEM,
                        entity=self.__class__.__name__,
                        error_text=str(exc),
                    ) from exc

        return UpdatedChatParticipantsProtocol(are_updated=True)
