"""
backend.apps.account.resources.access_token_retrieving
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_token import (
    ExtractedQueryAccessToken,
)
from backend.apps.account.extractors.extracted_websockets import (
    ExtractedWebsockets,
)
from backend.apps.account.signals.access_token_retrieved import (
    AccessTokenRetrieved_,
)
from backend.apps.account.stores.access_token import AccessToken
from backend.apps.account.stores.account_last_seen import AccountLastSeen
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.permissions import Not
from backend.utils.views import action


class AccessTokenRetrieving:
    """
    Mixin which adds an action to retrieve the auth token
    """

    @action(
        'account/access-token/{token}/',
        'GET',
        permissions=Not(IsAuthenticated),
    )
    async def retrieve_access_token(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for the access token retrieving
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._access_token_retrieving_flow(
                    connection, request
                ).resolved(intro)
            ),
            request.app['pool'],
        )

        if outro.is_ready and outro.response is not None:
            return outro.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @staticmethod
    def _access_token_retrieving_flow(
        connection: PoolConnectionProxy,
        request: web.Request,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'access_token': AccessToken(request=request),
                    'access_token_retrieved': AccessTokenRetrieved_(),
                    'db_connected': DBConnector(connection),
                    'extracted_token': ExtractedQueryAccessToken(),
                    'extracted_websockets': ExtractedWebsockets(),
                    'last_seen': AccountLastSeen(),
                }
            )
            .with_relations(
                {
                    'access_token_retrieved': {
                        # get access and refresh tokens from the token or code received by email or phone
                        'access_token': [
                            'db_connected',
                            'extracted_token',
                            'extracted_websockets',
                        ],
                        # register the login action to the ts_last_seen column
                        'last_seen': [
                            'db_connected',
                            'access_token',
                        ],
                    }
                }
            )
        )
