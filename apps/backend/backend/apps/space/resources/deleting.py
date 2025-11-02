"""
backend.apps.space.resources.deleting
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space.signals.deleted import Deleted
from backend.apps.space.stores.deleted_space import DeletedSpace
from backend.apps.space.validators.allowed_deleted_space import (
    AllowedDeletedSpace,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsSpaceOwner
from backend.utils.views import action


class Deleting:
    """
    Mixin which adds an action to delete the specific Space
    """

    @action(r'space/{space_id:\d+}/', 'DELETE', permissions=IsSpaceOwner)
    async def delete_space(self, request: web.Request) -> web.Response:
        """
        Resource for deleting the space with specified ID
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._space_deleting_flow(
                connection, request
            ).resolved(intro),
            request.app['pool'],
            global_transaction=True,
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
    def _space_deleting_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Space deleting flow
        """

        return (
            Reflow()
            .with_components(
                {
                    'allowed_deleted_space': AllowedDeletedSpace(),
                    'analytics_webhook': AnalyticsWebhook(request=request),
                    'db_connected': DBConnector(connection),
                    'deleted': Deleted(),
                    'deleted_space': DeletedSpace(request=request),
                    'extracted_space_id': ExtractedSpaceId_(),
                }
            )
            .with_relations(
                {
                    'deleted': {
                        'deleted_space': [
                            'db_connected',
                            'extracted_space_id',
                            {
                                'allowed_deleted_space': [
                                    'db_connected',
                                    'extracted_space_id',
                                ]
                            },
                        ],
                        # push analytics data
                        'analytics_webhook': [
                            'deleted_space',
                        ],
                    },
                }
            )
        )
