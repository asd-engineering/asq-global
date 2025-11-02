"""
backend.apps.account.resources.facebook_user_data_deletion
"""

import http
from typing import Any

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_facebook_signed_request import (
    ExtractedFacebookSignedRequest,
)
from backend.apps.account.signals.deleted import Deleted
from backend.apps.account.stores.user_data_deletion import UserDataDeletion
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class FacebookUserDataDeletion:
    """
    Mixin which adds a callback for Facebook user data deletion.
    https://developers.facebook.com/docs/development/create-an-app/app-dashboard/data-deletion-callback.
    Required for the Facebook Oauth2 application.
    """

    @action('account/facebook/data-deletion/', 'POST', permissions=AllowAny)
    async def user_data_deletion_callback(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for the POST request of the user data deletion Facebook callback.
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._user_data_deletion_flow(connection).resolved(intro)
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
    def _user_data_deletion_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'deleted': Deleted(),
                    'extracted_facebook_signed_request': ExtractedFacebookSignedRequest(),
                    'user_data_deletion': UserDataDeletion(),
                }
            )
            .with_relations(
                {
                    'deleted': {
                        'user_data_deletion': [
                            'extracted_facebook_signed_request',
                        ]
                    }
                }
            )
        )

    @action('account/facebook/data-deletion/', 'GET', permissions=AllowAny)
    async def user_data_deletion_callback_check(
        self, *args: Any, **kwargs: Any
    ) -> web.Response:
        """
        Resource for the GET request of the Facebook user data deletion when checking the resource.
        """

        return web.json_response({}, status=http.HTTPStatus.OK)
