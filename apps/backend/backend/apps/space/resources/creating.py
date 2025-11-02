"""
backend.apps.space.resources.creating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space.extractors.extracted_space_fields_ import (
    ExtractedSpaceFields_,
)
from backend.apps.space.signals.created_ import Created_
from backend.apps.space.stores.created_space import CreatedSpace
from backend.apps.space_category.extractors.extracted_space_categories_fields import (
    ExtractedSpaceCategoriesFields_,
)
from backend.apps.space_category.stores.created_space_categories import (
    CreatedSpaceCategories,
)
from backend.apps.space_category.validators.valid_space_categories_fields import (
    ValidSpaceCategoriesFields,
)
from backend.apps.space_service.stores.bulk_created_space_services import (
    VenueServicesToSingleSpaceActivator,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class Creating:
    """
    Mixin which adds an action to create a new Space
    """

    @action('space/', 'POST', permissions=IsAuthenticated)
    async def create_space(self, request: web.Request) -> web.Response:
        """
        Resource for adding a new space
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._space_creation_flow(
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
    def _space_creation_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'analytics_webhook': AnalyticsWebhook(request=request),
                    'created': Created_(),
                    'created_space': CreatedSpace(),
                    'created_space_categories': CreatedSpaceCategories(),
                    'db_connected': DBConnector(connection),
                    'extracted_space_fields': ExtractedSpaceFields_(),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'extracted_space_categories_fields': ExtractedSpaceCategoriesFields_(),
                    'space_services_activator': VenueServicesToSingleSpaceActivator(),
                    'valid_space_categories_fields': ValidSpaceCategoriesFields(),
                }
            )
            .with_relations(
                {
                    'created': {
                        # create space
                        'created_space': [
                            'db_connected',
                            'extracted_space_fields',
                            'extracted_venue_id',
                        ],
                        # create space categories
                        'created_space_categories': [
                            'db_connected',
                            {
                                'valid_space_categories_fields': 'extracted_space_categories_fields'
                            },
                            'created_space',
                        ],
                        # add all venue services to the newly created space
                        'space_services_activator': [
                            'db_connected',
                            'created_space',
                        ],
                        # push analytics data
                        'analytics_webhook': [
                            'created_space',
                        ],
                    }
                }
            )
        )
