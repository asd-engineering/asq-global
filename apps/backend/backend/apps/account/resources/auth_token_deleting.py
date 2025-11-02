"""
backend.apps.account.resources.auth_token_deleting
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_token import (
    ExtractedAccessToken_,
)
from backend.apps.account.signals.auth_token_deleted import AuthTokenDeleted
from backend.apps.account.stores.deleted_auth_token import DeletedAuthToken
from backend.apps.account.stores.restored_user_role import RestoredUserRole
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores import DBConnector, db_transaction_wrapper
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class AuthTokenDeleting:
    """
    Mixin which adds an action to delete the auth token
    """

    @action('account/logout/', 'GET', permissions=IsAuthenticated)
    async def delete_auth_token(self, request: web.Request) -> web.Response:
        """
        Resource for the auth token deleting (logging out)
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._auth_token_deleting_flow(connection, request).resolved(
                    intro
                )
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
    def _auth_token_deleting_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'auth_token_deleted': AuthTokenDeleted(),
                    'db_connected': DBConnector(connection),
                    'deleted_auth_token': DeletedAuthToken(request=request),
                    'extracted_access_token': ExtractedAccessToken_(),
                    'restored_user_role': RestoredUserRole(),
                }
            )
            .with_relations(
                {
                    'auth_token_deleted': {
                        'restored_user_role': [
                            'db_connected',
                            {'deleted_auth_token': 'extracted_access_token'},
                        ]
                    }
                }
            )
        )
