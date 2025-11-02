"""
backend.apps.team.stores.sent_invitation
"""

import hashlib
import json
import time

from aioredis import Redis

from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountsProtocol
from backend.apps.event.types import EventNames
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class SentInvitation(Flowable, AccountMixin):
    """
    AccountsProtocol -> (
        SentInvitation
    ) -> AccountsProtocol
    """

    # Inputs
    _venue_managers: AccountsProtocol

    async def output(self) -> AccountsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        cache = self._request.app['redis']
        venue_managers = self._venue_managers.accounts

        for account in venue_managers:
            try:
                await self._handle_sending_flow(cache, account)
            except Exception as exc:
                raise exceptions.ProcessingError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_key='email.sending_error',
                    error_text='Could not send invitation email to the team member',
                ) from exc

        return AccountsProtocol(accounts=venue_managers)

    async def _handle_sending_flow(
        self,
        cache: Redis,
        account: AccountModel,
    ) -> None:
        """
        Handle invitation email sending flow
        """

        # check if request for auth was done before (cached)
        request_for_auth_token_key = f'request_for_auth_token:{account.email}'
        send_data = await self.retry_cached(
            cache=cache,
            key=request_for_auth_token_key,
            func=self._send_invitation,
            request=self._request,
        )
        if send_data:
            return

        token = self._generate_auth_token(account)
        while await cache.get(self._auth_token_key(token)):
            # generate a new token until it will be unique
            token = self._generate_auth_token(account)

        first_name = account.first_name
        last_name = account.last_name
        user_name = ' '.join([first_name, last_name])
        user_locale = account.locale.lower()

        auth_token_info = {
            'id': account.account_id,
            'user_name': user_name,
            'locale': user_locale,
            'request_for_auth_token_key': request_for_auth_token_key,
        }
        await cache.set(
            self._auth_token_key(token),
            json.dumps(auth_token_info),
        )
        await cache.expire(
            self._auth_token_key(token), settings.AUTH_TOKEN_LIFETIME
        )

        request_for_auth = {
            'token': token,
            'email': account.email,
            'account_id': account.account_id,
            'user_name': user_name,
            'locale': user_locale,
            'login': account.email,
            'is_email': True,
        }
        await self.run_and_cache(
            cache,
            request_for_auth_token_key,
            self._send_invitation,
            **request_for_auth,
        )

        if not settings.DEBUG:
            request_for_auth.pop('token', None)
            request_for_auth.pop('code', None)

    @staticmethod
    def _generate_auth_token(account: AccountModel) -> str:
        """
        Generate auth token for the current user
        """

        return hashlib.sha512(
            f'{account.account_id}:{time.time()}'.encode()
        ).hexdigest()[:9]

    @staticmethod
    def _auth_token_key(token: str) -> str:
        """
        Create auth token key for cache
        """

        return f'auth_token:{token}'

    async def _send_invitation(
        self,
        token: str,
        email: str,
        **kwargs,
    ) -> None:
        """
        Send invitation email to the user
        """

        user_name = kwargs.get('user_name')
        user_locale = kwargs.get('locale')

        account: AccountModel = self._request.get('account')
        vendor_first_name = account.first_name
        vendor_last_name = account.last_name
        vendor_name = ' '.join([vendor_first_name, vendor_last_name])
        organisation_name = account.organisation_name

        verification_link = (
            f'{settings.SITE_URL}?token={token}'
            '&utm_campaign=team_member_invitation&utm_id=team_member_invitation&utm_medium=email'
            f'&utm_source=vendor'
        )

        message_task = {
            'task': 'send_email',
            'task_args': (),
            'task_kwargs': {
                'event_name': EventNames.TEAM_MEMBER_INVITED.value,
                'task_queue_id': None,
                'payload': {
                    'name': user_name,
                    'locale': user_locale,
                    'email': email,
                    'organisation_name': organisation_name,
                    'vendor_name': vendor_name,
                    'verification_link': verification_link,
                },
            },
        }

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
