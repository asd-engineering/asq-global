"""
backend.apps.account.resources.access_token_refreshing
"""

from aiohttp import web

from backend.apps.account.extractors.extracted_token import (
    ExtractedRefreshToken,
)
from backend.apps.account.signals.access_token_refreshed import (
    AccessTokenRefreshed,
)
from backend.apps.account.stores.refreshed_access_token import (
    RefreshedAccessToken,
)
from backend.apps.base.protocols import IntroProtocol
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.views import action


class AccessTokenRefreshing:
    """
    Mixin which adds an action to refresh the auth token
    """

    @action('account/refresh-token/', 'POST')
    async def refresh_access_token(self, request: web.Request) -> web.Response:
        """
        Resource for the access token refreshing
        """

        intro = IntroProtocol(request)
        outro = await self._access_token_refreshing_flow(request)
        outro_resolved = await outro.resolved(intro)

        if outro_resolved.is_ready and outro_resolved.response is not None:
            return outro_resolved.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @staticmethod
    async def _access_token_refreshing_flow(request: web.Request) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'extracted_refresh_token': ExtractedRefreshToken(),
                    'refresh_access_token': RefreshedAccessToken(
                        request=request
                    ),
                    'access_token_refreshed': AccessTokenRefreshed(),
                }
            )
            .with_relations(
                {
                    'access_token_refreshed': {
                        'refresh_access_token': 'extracted_refresh_token'
                    }
                }
            )
        )
