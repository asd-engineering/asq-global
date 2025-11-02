"""
backend.apps.account.stores.access_token
"""

import json
from typing import Any, Dict

from asyncpg import Record
from buildpg import Values, funcs, V

from backend.apps.account.extractors.protocols import (
    ExtractedQueryAccessTokenProtocol,
    ExtractedEmailTokenProtocol,
)
from backend.apps.account.extractors.protocols import (
    ExtractedWebsocketsProtocol,
)
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.account.stores.protocols import AccountProtocol
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class AccessToken(Flowable, SQLReadingMixin, AccountMixin):
    """
    DBConnectedProtocol |
    ExtractedTokenProtocol |
    ExtractedWebsocketsProtocol -> (
        AccessToken
    ) -> AccountProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_query_token: ExtractedQueryAccessTokenProtocol
    _extracted_websockets: ExtractedWebsocketsProtocol

    # States
    SQL_FILE_PATH: str = 'apps/account/queries/validate_account_email.sql'

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        cache = self._request.app['redis']
        access_token_by_email_token = await cache.get(
            self._auth_token_key(self._extracted_query_token.token)
        )
        access_token_by_phone_code = await cache.get(
            self._phone_code_key(self._extracted_query_token.token)
        )
        auth_token_info = (
            access_token_by_email_token or access_token_by_phone_code
        )

        if auth_token_info:
            auth_token_info = json.loads(auth_token_info)
            account_id = auth_token_info.get('id')
            if account_id:
                await cache.delete(
                    self._auth_token_key(self._extracted_query_token.token)
                )
                await cache.delete(
                    self._phone_code_key(self._extracted_query_token.token)
                )
                if auth_token_info.get('request_for_auth_token_key'):
                    await cache.delete(
                        auth_token_info['request_for_auth_token_key']
                    )

                account_id = int(account_id)
                account = await self._handle_sql_query(account_id)

                # TODO: How to delete previous access and refresh tokens from Redis?

                data = await self._account_with_tokens(cache, dict(account))
                websockets = self._extracted_websockets.websockets.get(
                    str(account_id), ()
                )

                for ws in websockets:
                    try:
                        if not ws.closed:
                            await ws.send_json(
                                {'event': 'authorization', 'data': data}
                            )
                    except (RuntimeError, ConnectionResetError) as exc:
                        logger.warning(
                            'Account details failed to be sent via websockets'
                        )
                        logger.warning(exc)
                        logger.info(f'Websockets set: {websockets}')

                data['websockets_connected'] = bool(websockets)

                return AccountProtocol(account=AccountModel(**data))

        error_class = (
            exceptions.JsonBadRequest
            if self._extracted_query_token.token.isdigit()
            else exceptions.ApiPermissionError
        )

        raise error_class(
            entity='account',
            error_text='Auth token is invalid',
            error_key='account.verification_code_incorrect',
            error_type=exceptions.ErrorTypes.VALIDATION,
            error_meta={
                'auth_token': auth_token_info,
                'token': self._extracted_query_token.token,
            },
        )

    @staticmethod
    def _auth_token_key(token):
        return f'auth_token:{token}'

    async def _handle_sql_query(self, account_id: int) -> Record:
        """
        Create SQL where clause and execute query
        """

        sql_values = self._prepare_sql_values(account_id)

        # update account record (set email verified)
        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'account_id': account_id},
            ) from exc
        else:
            return account

    @staticmethod
    def _prepare_sql_values(account_id: int) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(account_id, 'int')
        values = Values(
            email_verified=funcs.cast(True, 'boolean'),
            email=funcs.cast(None, 'varchar'),
            is_pending_update=funcs.cast(None, 'boolean'),
        )

        return {
            'account_id': account_id,
            'values': values,
        }


class AccessTokenByEmailToken(Flowable, SQLReadingMixin, AccountMixin):
    """
    DBConnectedProtocol |
    ExtractedEmailTokenProtocol -> (
        AccessTokenByEmailToken
    ) -> AccountProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_email_token: ExtractedEmailTokenProtocol

    # States
    SQL_FILE_PATH: str = 'apps/account/queries/specific_account.sql'

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        cache = self._request.app['redis']
        cache_details = await cache.get(
            self._email_token_key(self._extracted_email_token.email_token)
        )
        data = None

        if cache_details:
            email_token_info = json.loads(cache_details)
            account_id = email_token_info.get('account_id')
            if account_id:
                sql_values = self._prepare_sql_values(int(account_id))

                try:
                    account = await self.run_query('fetchrow_b', **sql_values)
                except Exception as exc:
                    raise exceptions.RecordReadingError(
                        entity=self.__class__.__name__,
                        error_text=str(exc),
                    ) from exc

                try:
                    data = await self._account_with_tokens(
                        cache, dict(account)
                    )
                except TypeError:
                    return AccountProtocol(account=data)
                else:
                    return AccountProtocol(account=AccountModel(**data))

        return AccountProtocol(account=data)

    @staticmethod
    def _prepare_sql_values(account_id: int) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('a.account_id') == funcs.cast(account_id, 'int')

        return {
            'where': where_clause,
        }

    @staticmethod
    def _email_token_key(token):
        return f'email_token:{token}'
