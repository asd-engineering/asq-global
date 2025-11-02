"""
backend.apps.slug.resources.reading
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.account_id_ import AccountId_
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.slug.extractors.extracted_slug_levels_ import (
    ExtractedSlugLevels_,
)
from backend.apps.slug.signals.read import Read
from backend.apps.slug.validators.completed_instance_by_slug import (
    CompletedInstanceBySlug,
)
from backend.apps.slug.validators.slug_levels import SlugLevels
from backend.apps.space.stores.specific_space import SpecificSpaceBySlug
from backend.apps.venue.stores.specific_venue import SpecificVenueBySlug
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import (
    AllowAny,
    And,
    IsInstanceHiddenWhenUnpublished,
)
from backend.utils.views import action


class Reading:
    """
    Mixin which adds an action to return an instance by posted slug
    """

    @action(
        '', 'POST', permissions=And(AllowAny, IsInstanceHiddenWhenUnpublished)
    )
    async def fetch_instance_by_slug(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for the instance information fetching by slug
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._instance_fetching_flow(
                connection
            ).resolved(intro),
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
    def _instance_fetching_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'account_id': AccountId_(),
                    'db_connected': DBConnector(connection),
                    'extracted_slug_levels': ExtractedSlugLevels_(),
                    'completed_instance_by_slug': CompletedInstanceBySlug(),
                    'read': Read(),
                    'slug_levels': SlugLevels(),
                    'space': SpecificSpaceBySlug(),
                    'venue': SpecificVenueBySlug(),
                }
            )
            .with_relations(
                {
                    'read': {
                        'completed_instance_by_slug': {
                            'venue': [
                                'db_connected',
                                {'slug_levels': 'extracted_slug_levels'},
                            ],
                            'space': [
                                'account_id',
                                'db_connected',
                                'slug_levels',
                            ],
                        }
                    }
                }
            )
        )
