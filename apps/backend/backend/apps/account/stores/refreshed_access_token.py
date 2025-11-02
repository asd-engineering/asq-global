"""
backend.apps.account.stores.refreshed_access_token
"""

import jwt

from backend.apps.account.extractors.protocols import (
    ExtractedRefreshTokenProtocol,
)
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.stores.protocols import RefreshedAccessTokenProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class RefreshedAccessToken(Flowable, SQLReadingMixin, AccountMixin):
    """
    ExtractedRefreshTokenProtocol -> (
        RefreshedAccessToken
    ) -> RefreshedAccessTokenProtocol
    """

    # Inputs
    _refresh_token: ExtractedRefreshTokenProtocol

    async def output(self) -> RefreshedAccessTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        cache = self._request.app['redis']
        refresh_token = self._refresh_token.token

        current_refresh_token = await cache.get(
            self._refresh_token_key(refresh_token)
        )

        if current_refresh_token:
            payload = jwt.decode(
                current_refresh_token,
                settings.REFRESH_TOKEN_KEY,
                algorithms=['HS256'],
            )
            current_access_token = payload.get('access_token')

            # delete old tokens
            await self._delete_access_tokens(
                cache=cache,
                access_token=current_access_token,
                refresh_token=refresh_token,
            )

            # generate new tokens
            access_token, refresh_token = await self._update_tokens(
                cache,
                {'id': payload.get('id'), 'email': payload.get('email')},
                request=self._request,
            )
            return RefreshedAccessTokenProtocol(
                is_access_token_refreshed=True,
                access_token=access_token,
                refresh_token=refresh_token,
            )

        raise exceptions.JsonBadRequest(
            error_type=exceptions.ErrorTypes.VALIDATION,
            entity='account',
            error_text='Refresh token is incorrect or expired',
        )
