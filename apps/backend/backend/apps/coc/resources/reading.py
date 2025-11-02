"""
backend.apps.coc.resources.reading
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.coc.extractors.extracted_kvk_id import ExtractedKvkId
from backend.apps.coc.signals.read import Read
from backend.apps.coc.stores.specific_coc_data import SpecificCocData
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores import db_transaction_wrapper
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class Reading:
    """
    Mixin which adds an action to read the specific CoC
    """

    @action('get_address/{kvk_id}/', 'GET', permissions=AllowAny)
    async def read_coc(self, request: web.Request) -> web.Response:
        """
        Resource for fetch CoC information by CoC ID
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._reading_flow(connection).resolved(intro),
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
    def _reading_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'coc_data': SpecificCocData(),
                    'db_connected': DBConnector(connection),
                    'extracted_kvk_id': ExtractedKvkId(),
                    'read': Read(),
                }
            )
            .with_relations(
                {
                    'read': {
                        'coc_data': [
                            'db_connected',
                            'extracted_kvk_id',
                        ]
                    }
                }
            )
        )
