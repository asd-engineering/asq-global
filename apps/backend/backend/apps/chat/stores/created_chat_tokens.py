"""
backend.apps.order.chat.created_chat_tokens
"""

from typing import Dict, List, Any

from buildpg import funcs, Values, MultipleValues
from stream_chat import StreamChatAsync

from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.chat.stores.protocols import CreatedChatTokensProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.team.stores.protocols import (
    CreatedTeamMemberAccountsProtocol,
)
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedChatTokens(Flowable, SQLReadingMixin):
    """
    CreatedTeamMemberAccountsProtocol |
    AccountProtocol |
    BookingAccountProtocol |
    DBConnectedProtocol -> ( CreatedChatTokens ) -> CreatedChatTokensProtocol
    """

    SQL_FILE_PATH: str = 'apps/chat/queries/created_chat_tokens.sql'

    # Inputs
    _created_team_members: CreatedTeamMemberAccountsProtocol
    _created_account: AccountProtocol
    _social_account: AccountProtocol
    _booking_account_protocol: BookingAccountProtocol
    _db_connected: DBConnectedProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return hasattr(self, '_db_connected') and (
            # when user is signing up with email
            hasattr(self, '_created_account')
            # when user is signing up with social networks
            or hasattr(self, '_social_account')
            # when team member is being invited
            or hasattr(self, '_created_team_members')
            # when the booking payer is being created
            or hasattr(self, '_booking_account_protocol')
        )

    async def output(self) -> CreatedChatTokensProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = await self._prepare_sql_values()
        accounts_with_token = sql_values.pop('accounts_with_token')

        if accounts_with_token:
            try:
                await self.run_query('execute_b', **sql_values)
            except Exception as exc:
                raise exceptions.RecordUpdatingError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc

        created = bool(accounts_with_token)
        return CreatedChatTokensProtocol(are_tokens_created=created)

    async def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if hasattr(self, '_created_team_members'):
            accounts = self._created_team_members.new_accounts
        elif hasattr(self, '_created_account'):
            accounts = [self._created_account.account]
        elif (
            hasattr(self, '_booking_account_protocol')
            and self._booking_account_protocol.payer
        ):
            accounts = [self._booking_account_protocol.payer]
        else:
            accounts = [self._social_account.account]

        accounts_with_token = [
            {
                'account_id': account.account_id,
                'chat_user_id': account.chat_user_id,
                'chat_token': account.chat_token,
            }
            for account in accounts
        ]
        await self._create_chat_tokens(accounts_with_token)

        values = [
            Values(
                account_id=funcs.cast(account['account_id'], 'int'),
                chat_token=funcs.cast(account['chat_token'], 'varchar'),
            )
            for account in accounts_with_token
        ]
        multiple_values = MultipleValues(*values)

        return {
            'accounts_with_token': accounts_with_token,
            'values': multiple_values,
        }

    async def _create_chat_tokens(
        self, accounts_with_token: List[Dict[str, str]]
    ) -> None:
        # create chat token for users who don't have it yet
        for account in accounts_with_token:
            account_id = account.get('account_id')
            chat_user_id = account.get('chat_user_id')
            chat_token = account.get('chat_token')

            if not chat_user_id:
                raise exceptions.RecordCreatingError(
                    error_type=exceptions.ErrorTypes.GENERAL,
                    error_text='Chat user ID is missing. Chat token creation terminated',
                    error_meta={'account_id': account_id},
                    entity='chat',
                )

            if not chat_token and not settings.CHAT_DISABLED:
                async with StreamChatAsync(
                    api_key=settings.STREAM_API_KEY,
                    api_secret=settings.STREAM_API_SECRET,
                ) as chat_client:
                    try:
                        chat_token = chat_client.create_token(
                            user_id=str(chat_user_id)
                        )
                    except Exception as exc:
                        logger.error(str(exc))
                        raise exceptions.FailedServiceCallError(
                            error_type=exceptions.ErrorTypes.SYSTEM,
                            entity=self.__class__.__name__,
                            error_text=str(exc),
                        ) from exc
                    else:
                        account['chat_token'] = chat_token
