"""
backend.apps.space.resources.reading
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.account_id_ import AccountId_
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space.stores.specific_space import SpecificSpaceById
from backend.apps.space.signals.read_ import Read_
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import (
    HideSpaceWhenUnpublished,
    And,
    IsSpaceOwner,
)
from backend.utils.views import action


class Reading:
    """
    Mixin which adds an action to read the specific Space
    """

    @action(
        r'space/{space_id:\d+}/',
        'GET',
        permissions=And(IsSpaceOwner, HideSpaceWhenUnpublished),
    )
    async def read_space(self, request: web.Request) -> web.Response:
        """
        Resource for fetch the space with specified ID
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._space_reading_flow(connection).resolved(
                intro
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
    def _space_reading_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_account_id': AccountId_(),
                    'extracted_space_id': ExtractedSpaceId_(),
                    'space': SpecificSpaceById(),
                    'read': Read_(),
                }
            )
            .with_relations(
                {
                    'read': {
                        'space': [
                            'db_connected',
                            'extracted_account_id',
                            'extracted_space_id',
                        ]
                    }
                }
            )
        )
