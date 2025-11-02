"""
backend.apps.account.stores.deleted_auth_token
"""

import jwt

from backend.apps.account.extractors.protocols import (
    ExtractedAccessTokenProtocol,
)
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.stores.protocols import DeletedAuthTokenProtocol
from backend.main import settings
from backend.reflow import Flowable


class DeletedAuthToken(Flowable, AccountMixin):
    """
    ExtractedAccessTokenProtocol -> (
        DeletedAuthToken
    ) -> DeletedAuthTokenProtocol
    """

    # Inputs
    _extracted_access_token: ExtractedAccessTokenProtocol

    async def output(self) -> DeletedAuthTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        cache = self._request.app['redis']
        access_token = self._extracted_access_token.access_token

        payload = jwt.decode(
            access_token, settings.ACCESS_TOKEN_KEY, algorithms=['HS256']
        )
        account_id = payload.get('id')

        # restore refresh token to delete it from Redis
        payload['access_token'] = access_token

        if refresh_token := jwt.encode(payload, settings.REFRESH_TOKEN_KEY):
            await self._delete_access_tokens(
                cache, access_token, refresh_token
            )
        return DeletedAuthTokenProtocol(
            account_id=account_id, is_auth_token_deleted=True
        )
