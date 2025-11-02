"""
backend.utils.mixins.account_mixin
"""

import base64
import datetime
import hashlib
import json
import time
from typing import Any, Callable, Dict, Optional, Tuple, Union

import dateutil.parser as parser
import jwt
from aiohttp import web
from aiojobs.aiohttp import spawn
from aioredis.client import Redis

from backend.apps.account.types import LocaleType
from backend.apps.event.types import EventNames
from backend.main import settings, logger
from backend.utils import exceptions
from backend.utils.misc import generate_code, normalize_phone


class AccountMixin:
    @staticmethod
    def has_user_event_permission(date: str):
        """
        Check if user has an event permission.
        User has an event permission when user creation date is below the event permission date.

        Example:
        1. User is created at `2022-09-10 15:00`, event permission is set to `2022-09-10 22:00`. Event permission starts
           at 22:00 while the user has been registered at 15:00. Allowed.
        2. User is created at `2022-09-10 15:00`, event permission is set to `2022-09-09 15:00`. Event permission
           started yesterday at 15:00 while the user has been registered at 15:00 today. Denied.
        """

        return parser.parse(date) > datetime.datetime.now()

    async def generate_and_cache_phone_code(
        self,
        cache: Redis,
        expire=settings.AUTH_TOKEN_LIFETIME,
        **cache_data,
    ):
        """
        Generates unique phone code and saves the `cache_data` to Redis.
        """

        code = generate_code()
        key = self._phone_code_key(code)
        while await cache.get(key):
            # generate a new code until it will be unique
            code = generate_code()
            key = self._phone_code_key(code)

        await cache.set(key, json.dumps(cache_data))
        await cache.expire(key, expire)
        return code

    @staticmethod
    async def retry_cached(
        cache: Redis,
        key: str,
        func: Callable,
        delay: int = settings.RESEND_AUTH_TOKEN_DELAY,
        lifetime: int = settings.ACCESS_TOKEN_LIFETIME,
        request: Optional[web.Request] = None,
    ) -> Optional[Dict[str, Any]]:
        # at first, check if request for auth was done before (cached)
        data = await cache.get(key)
        data = json.loads(data) if data else None

        if data and ('last_send' in data) and ('send_timest' in data):
            if (time.time() - data['last_send']) < delay:
                # raise error if last sent time was less than #seconds ago
                raise exceptions.TooManyRequestsError(
                    entity='account',
                    error_key='rate_limit',
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    error_meta={'available_at': data['last_send'] + delay},
                )

            # resend cached token and code if they didn't expire yet
            cache_data = data.copy()
            data.pop('last_send', None)
            send_timest = data.pop('send_timest')

            now = time.time()
            cache_data['last_send'] = now
            expire = send_timest + lifetime - time.time()
            if expire < 0:
                expire = lifetime

            await cache.set(key, json.dumps(cache_data))
            await cache.expire(key, int(expire))

            cache_data['request'] = request

            await func(**cache_data)
            cache_data.pop('request', None)
            return cache_data

        # Otherwise
        return None

    @staticmethod
    async def run_and_cache(
        cache: Redis,
        key: str,
        func: Callable,
        expire: int = settings.AUTH_TOKEN_LIFETIME,
        **data,
    ) -> None:  # sourcery skip: dict-assign-update-to-union
        await func(**data)

        data.pop('request', None)

        now = time.time()
        data.update({'last_send': now, 'send_timest': now})
        await cache.set(key, json.dumps(data))
        await cache.expire(key, expire)

    @staticmethod
    async def cache(
        cache: Redis,
        key,
        expire=settings.AUTH_TOKEN_LIFETIME,
        **data,
    ):  # sourcery skip: dict-assign-update-to-union
        """
        Save data into the cache
        """

        now = time.time()
        data.update({'last_send': now, 'send_timest': now})
        await cache.set(key, json.dumps(data))
        await cache.expire(key, expire)

    @staticmethod
    def _phone_code_key(code: str) -> str:
        """
        Build phone code key for Redis querying
        """

        return f'phone_code:{code}'

    @staticmethod
    def _refresh_token_key(token: Union[str, bytes]) -> str:
        """
        Build refresh token key for Redis querying
        """

        return f'refresh_token:{token}'

    @staticmethod
    def _access_token_key(token: Union[str, bytes]) -> str:
        """
        Build access token key for Redis querying
        """

        return f'{settings.ACCESS_TOKEN_CACHE_PREFIX}:{token}'

    @staticmethod
    def verification_cache_key(method: str, value: str) -> str:
        """
        Build verification cache key for Redis querying

        :param method: email|phone
        :param value: test@gmail.com | +3160000000
        :return: # verification_request:email:test@gmail.com
        """

        return f'verification_request:{method}:{value}'

    async def _delete_access_tokens(
        self,
        cache: Redis,
        access_token,
        refresh_token,
        request: web.Request = None,
    ):
        """
        Delete access and refresh tokens from Redis
        """

        if request is not None:
            await spawn(
                request,
                cache.delete(self._access_token_key(access_token)),
            )
            await spawn(
                request, cache.delete(self._refresh_token_key(refresh_token))
            )
        else:
            await cache.delete(self._access_token_key(access_token))
            await cache.delete(self._refresh_token_key(refresh_token))

    async def _account_with_tokens(
        self,
        cache: Redis,
        account: Dict[str, Any],
        request: web.Request = None,
    ) -> Dict[str, Any]:  # sourcery skip: dict-assign-update-to-union
        """
        Generate and save new access and refresh tokens to Redis,
        return account dict with tokens
        """

        # generate new tokens
        payload = {
            'id': account.get('account_id'),
            'email': account.get('email'),
        }
        access_token, refresh_token = await self._update_tokens(
            cache, payload, request=request
        )

        account.update(
            {'access_token': access_token, 'refresh_token': refresh_token}
        )
        account.pop('ts_created', None)
        account.pop('ts_updated', None)
        return account

    async def _update_tokens(
        self,
        cache: Redis,
        payload: Dict[str, Any],
        request: web.Request,
    ) -> Union[Tuple[str, str], Tuple[bytes, bytes]]:
        """
        Update cached access and refresh tokens for the account.
        Payload for the access token is the timestamp, account ID and account email.
        Payload for the refresh token is the timestamp, account ID, account email and access token.
        """

        payload['timest'] = time.time()

        access_token = jwt.encode(payload, settings.ACCESS_TOKEN_KEY)

        payload['access_token'] = access_token
        refresh_token = jwt.encode(payload, settings.REFRESH_TOKEN_KEY)

        if request is not None:
            await spawn(
                request,
                cache.set(
                    self._access_token_key(access_token),
                    access_token,
                ),
            )
            await spawn(
                request,
                cache.expire(
                    self._access_token_key(access_token),
                    settings.ACCESS_TOKEN_LIFETIME,
                ),
            )
            await spawn(
                request,
                cache.set(
                    self._refresh_token_key(refresh_token),
                    refresh_token,
                ),
            )
            await spawn(
                request,
                cache.expire(
                    self._refresh_token_key(refresh_token),
                    settings.REFRESH_TOKEN_LIFETIME,
                ),
            )
        else:
            await cache.set(
                self._access_token_key(access_token),
                access_token,
            )
            await cache.expire(
                self._access_token_key(access_token),
                settings.ACCESS_TOKEN_LIFETIME,
            )
            await cache.set(
                self._refresh_token_key(refresh_token),
                refresh_token,
            )
            await cache.expire(
                self._refresh_token_key(refresh_token),
                settings.ACCESS_TOKEN_LIFETIME,
            )
        return access_token, refresh_token

    async def send_phone_verification(
        self,
        token,
        account: dict,
        code: str,
        phone: Optional[str] = None,
        request: Optional[web.Request] = None,
        *args: Any,
        **kwargs: Any,
    ):
        """
        Send verification code in SMS via the message engine to validate the phone number of the user.
        """

        phone = phone or account.get('phone')
        locale = account.get('locale')
        account_role = account.get('account_state', '')
        token = base64.b64encode(f'{token}:{phone}'.encode()).decode()

        """
        base64 encoded result can have a '=' padding at the end (https://en.wikipedia.org/wiki/Base64).
        The padding is trimmed while the string is transporting through the browser as the
        browser can't parse the '=' sign as a part of the query parameter.
        The padding is being put back at the `ExtractedTokenProtocol` validation.
        """

        token = token.replace('=', '')

        verification_link = (
            f'{settings.SITE_URL}{f"/{locale.lower()}" if locale != LocaleType.NL.value else ""}'
            f'?verify-phone-with-link={token}'
            '&utm_campaign=phone_verification'
            '&utm_id=phone_verification'
            '&utm_medium=sms'
            f'&utm_source={account_role.lower()}'
        )

        message_task = {
            'task': 'send_sms',
            'task_args': (),
            'task_kwargs': {
                'event_name': EventNames.PHONE_VERIFICATION.value,
                'task_queue_id': None,
                'payload': [
                    {
                        'code': code,
                        'locale': locale.lower(),
                        'phone': normalize_phone(phone),
                        'verification_link': verification_link,
                    }
                ],
            },
        }

        nats = request.app['nats']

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
                error_meta={'phone': phone},
            ) from exc

    async def send_email_verification(
        self,
        token: str,
        account: Dict[str, Any],
        request: web.Request,
        email: Optional[str] = None,
        *args: Any,
        **kwargs: Any,
    ):
        """
        Send e-mail verification link to the user via the message engine.
        """

        current_email = account.get('email', email)
        first_name = account.get('first_name')
        locale = account.get('locale')
        account_role = account.get('account_state', '')
        token = base64.b64encode(
            f'{token}:{current_email}:{email}'.encode()
        ).decode()

        """
        base64 encoded result can have a '=' padding at the end (https://en.wikipedia.org/wiki/Base64).
        The padding is trimmed while the string is transporting through the browser as the
        browser can't parse the '=' sign as a part of the query parameter.
        The padding is being put back at the `ExtractedTokenProtocol` validation.
        """

        token = token.replace('=', '')

        verification_link = (
            f'{settings.SITE_URL}{f"/{locale.lower()}" if locale != LocaleType.NL.value else ""}'
            f'?verify-email={token}'
            '&utm_campaign=email_verification'
            '&utm_id=email_verification'
            '&utm_medium=email'
            f'&utm_source={account_role.lower()}'
        )

        message_task = {
            'task': 'send_email',
            'task_args': (),
            'task_kwargs': {
                'event_name': EventNames.SIGNUP_EMAIL_VERIFICATION.value,
                'task_queue_id': None,
                'payload': {
                    'name': first_name,
                    'locale': locale.lower(),
                    'email': current_email if email is None else email,
                    'verification_link': verification_link,
                },
            },
        }

        nats = request.app['nats']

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
                error_meta={
                    'email': current_email if email is None else email
                },
            ) from exc

    async def send_welcome_email(
        self,
        account: Dict[str, Any],
        request: web.Request,
        email: Optional[str] = None,
        **kwargs: Any,
    ):
        """
        Send welcome email to the user via the message engine
        """

        current_email = account.get('email', email)
        first_name = account.get('first_name')
        locale = account.get('locale')
        account_id = account.get('account_id')
        cache = kwargs.get('cache')
        account_role = account.get('account_state', '')

        # Generate email token and cache it
        email_token = await self.generate_email_token(account_id, cache)

        message_task = {
            'task': 'send_email',
            'task_args': (),
            'task_kwargs': {
                'event_name': EventNames.WELCOME_EMAIL.value,
                'task_queue_id': None,
                'payload': {
                    'name': first_name,
                    'locale': locale.lower(),
                    'email': current_email if email is None else email,
                    'email_token': email_token,
                    'utm_tags': {
                        'utm_campaign': 'welcome_email',
                        'utm_id': 'welcome_email',
                        'utm_medium': 'email',
                        'utm_source': account_role.lower(),
                    },
                },
            },
        }
        nats = request.app['nats']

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
                error_meta={
                    'email': current_email if email is None else email
                },
            ) from exc

    async def generate_email_token(self, account_id: int, cache: Redis) -> str:
        """
        Generate a token for autologin via emails.

        The token is a first 9 characters of a sha512 hexdigest of account ID with the current unix timestamp.
        """

        email_token = hashlib.sha512(
            f'{account_id}:{time.time()}'.encode()
        ).hexdigest()[:9]
        await self._cache_generated_email_token(cache, account_id, email_token)
        return email_token

    @staticmethod
    async def _cache_generated_email_token(
        cache: Redis, account_id: int, token: str
    ) -> None:
        """
        Save generated email token to Redis.

        The payload example {'account_id': '1'}
        """

        if not all([account_id, token, cache]):
            return

        auth_token_info = {'account_id': account_id}

        # set the token to Redis
        await cache.set(
            f'email_token:{token}',
            json.dumps(auth_token_info),
        )
        await cache.expire(
            f'email_token:{token}',
            settings.EMAIL_AUTH_TOKEN_LIFETIME,
        )
