"""
backend.apps.account.stores.auth_token
"""

import hashlib
import json
import time
from typing import Any, Dict

from asyncpg import Record
from buildpg import V, funcs

from backend.apps.account.extractors.protocols import ExtractedLoginProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.stores.protocols import AuthTokenProtocol
from backend.apps.event.types import EventNames
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.misc import normalize_phone


class AuthToken(Flowable, AccountMixin, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedLoginProtocol -> ( AuthToken ) -> AuthTokenProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/specific_account.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_login: ExtractedLoginProtocol

    async def output(self) -> AuthTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        # check if request for auth was done before (cached)
        request_for_auth_token_key = (
            f'request_for_auth_token:{self._extracted_login.login}'
        )

        cache = self._request.app['redis']
        send_data = await self.retry_cached(
            cache=cache,
            key=request_for_auth_token_key,
            func=self._send_auth_tokens,
            request=self._request,
        )

        if send_data:
            if settings.DEBUG or settings.TEST_MODE:
                data_for_auth = send_data
            else:
                data_for_auth = {'account_id': send_data['account_id']}

            return AuthTokenProtocol(data_for_auth=data_for_auth)

        # if request_for_auth doesn't exist (expired or first time) - generate_token, code and send link
        # get account instance by email or phone
        is_email = '@' in self._extracted_login.login
        account = await self._handle_sql_query(
            self._extracted_login.login, is_email=is_email
        )

        token = self._generate_auth_token(account)
        while await cache.get(self._auth_token_key(token)):
            # generate a new token until it will be unique
            token = self._generate_auth_token(account)

        first_name = account.get('first_name', '') or ''
        last_name = account.get('last_name', '') or ''
        user_name = ' '.join([first_name, last_name])
        user_locale = account.get('locale', '').lower()
        account_role = account.get('account_state', '')

        auth_token_info = {
            'id': account.get('account_id'),
            'user_name': user_name,
            'locale': user_locale,
            'account_role': account_role,
            'request_for_auth_token_key': request_for_auth_token_key,
        }
        await cache.set(
            self._auth_token_key(token),
            json.dumps(auth_token_info),
        )
        await cache.expire(
            self._auth_token_key(token),
            settings.AUTH_TOKEN_LIFETIME,
        )

        code = (
            None
            if is_email
            else await self.generate_and_cache_phone_code(
                cache, **auth_token_info
            )
        )

        request_for_auth = {
            'token': token,
            'code': code,
            'login': self._extracted_login.login,
            'is_email': is_email,
            'account_id': account.get('account_id'),
            'user_name': user_name,
            'locale': user_locale,
            'account_role': account_role,
        }
        await self.run_and_cache(
            cache,
            request_for_auth_token_key,
            self._send_auth_tokens,
            **request_for_auth,
        )

        if not settings.DEBUG:
            request_for_auth.pop('token', None)
            request_for_auth.pop('code', None)

        return AuthTokenProtocol(data_for_auth=request_for_auth)

    @staticmethod
    def _generate_auth_token(account: Record) -> str:
        """
        Generate auth token which is related to account_id
        """

        return hashlib.sha512(
            f'{account.get("account_id")}:{time.time()}'.encode()
        ).hexdigest()[:9]

    @staticmethod
    def _auth_token_key(token: str) -> str:
        """
        Create auth token key for cache
        """

        return f'auth_token:{token}'

    async def _send_auth_tokens(
        self,
        token: str,
        login: str,
        is_email: bool,
        code: str = None,
        **kwargs,
    ) -> None:
        """
        Send auth token via email or sms
        """

        user_name = kwargs.get('user_name')
        user_locale = kwargs.get('locale')
        account_role = kwargs.get('account_role', '')
        verification_link = (
            f'{settings.SITE_URL}?token={token}'
            '&utm_campaign=login&utm_id=login'
            f'&utm_medium={"email" if is_email else "sms"}&utm_source={account_role.lower()}'
        )

        # message task template
        message_task: Dict[str, Any] = {
            'task': '',
            'task_args': (),
            'task_kwargs': {
                'event_name': '',
                'payload': '',
                'task_queue_id': None,
            },
        }

        if is_email:
            message_task['task'] = 'send_email'
            message_task['task_kwargs'][
                'event_name'
            ] = EventNames.LOGIN_EMAIL_VERIFICATION.value
            message_task['task_kwargs']['payload'] = {
                'name': user_name,
                'locale': user_locale,
                'email': login,
                'verification_link': verification_link,
            }
        else:
            message_task['task'] = 'send_sms'
            message_task['task_kwargs'][
                'event_name'
            ] = EventNames.LOGIN_SMS_VERIFICATION.value
            message_task['task_kwargs']['payload'] = [
                {
                    'code': code,
                    'locale': user_locale,
                    'phone': login,
                    'verification_link': verification_link,
                }
            ]

        nats = self._request.app['nats']

        try:
            await nats.publish(
                'message_job', json.dumps(message_task).encode()
            )
        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

    async def _handle_sql_query(self, login: str, is_email: bool) -> Record:
        """
        Create SQL where clause and execute query
        """

        sql_values = self._prepare_sql_values(login, is_email)

        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if account is None:
                if is_email:
                    raise exceptions.NotFoundError(
                        error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                        entity='email',  # do not change, FE is using this field
                        error_key='email.not_found',
                        error_meta={
                            'email': login,
                            'class': self.__class__.__name__,
                        },
                    )
                else:
                    raise exceptions.NotFoundError(
                        error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                        entity='phone',  # do not change, FE is using this fields
                        error_key='phone.not_found',
                        error_meta={
                            'phone': login,
                            'class': self.__class__.__name__,
                        },
                    )
        return account

    @staticmethod
    def _prepare_sql_values(login: str, is_email: bool) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if is_email:
            where_clause = V('a.email') == funcs.cast(login, 'varchar')
        else:
            login = normalize_phone(login)
            where_clause = V('a.phone') == funcs.cast(login, 'varchar')

        return {
            'where': where_clause,
        }
