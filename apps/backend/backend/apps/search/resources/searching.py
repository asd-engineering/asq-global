"""
backend.apps.search.resources.searching
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.search.extractors.extracted_filters import ExtractedFilters
from backend.apps.search.extractors.extracted_search_location import (
    ExtractedSearchLocation,
)
from backend.apps.search.filters.with_search_input_clause import (
    WithSearchInputClause,
)
from backend.apps.search.filters.with_seats_clause import WithSeatsClause
from backend.apps.search.filters.with_categories_clause import (
    WithCategoriesClause,
)
from backend.apps.search.filters.with_collection_clause import (
    WithCollectionClause,
)
from backend.apps.search.filters.with_configurations_clause import (
    WithConfigurationsClause,
)
from backend.apps.search.filters.with_direct_booking_clause import (
    WithDirectBookingClause,
)
from backend.apps.search.filters.with_facilities_clause import (
    WithFacilitiesClause,
)
from backend.apps.search.filters.with_favorites_clause import (
    WithFavoritesClause,
)
from backend.apps.search.filters.with_features_clause import WithFeaturesClause
from backend.apps.search.filters.with_filters_clause import WithFiltersClause
from backend.apps.search.filters.with_post_payment_clause import (
    WithPostPaymentClause,
)
from backend.apps.search.filters.with_prices_clause import WithPricesClause
from backend.apps.search.filters.with_slots_clause import WithSlotsClause
from backend.apps.search.filters.with_social_venue_clause import (
    WithSocialVenueClause,
)
from backend.apps.search.search.with_search_clause import WithSearchClause
from backend.apps.search.signals.found import Found
from backend.apps.search.stores.found_locations import FoundLocations
from backend.apps.search.stores.search_histogram_constructor import (
    SearchHistogramConstructor,
)
from backend.apps.search.stores.similarity_suggestions import (
    SimilaritySuggestions,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class Searching:
    """
    Mixin which adds an action to search for spaces with the provided filters.
    """

    @action('venue/find/', 'POST', permissions=AllowAny)
    async def search(self, request: web.Request) -> web.Response:
        """
        Filtering and/or searching spaces with pagination.
        """
        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._searching_flow(
                connection, request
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
    def _searching_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components for finding process
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_filters': ExtractedFilters(),
                    'extracted_search_location': ExtractedSearchLocation(),
                    'found': Found(),
                    'found_locations': FoundLocations(request=request),
                    'histogram_constructor': SearchHistogramConstructor(),
                    'similarity_suggestions': SimilaritySuggestions(),
                    'with_categories_clause': WithCategoriesClause(),
                    'with_collection_clause': WithCollectionClause(),
                    'with_configurations_clause': WithConfigurationsClause(),
                    'with_direct_booking_clause': WithDirectBookingClause(),
                    'with_facilities_clause': WithFacilitiesClause(),
                    'with_favorites_clause': WithFavoritesClause(
                        request=request
                    ),
                    'with_features_clause': WithFeaturesClause(),
                    'with_filters_clause': WithFiltersClause(),
                    'with_post_payment_clause': WithPostPaymentClause(),
                    'with_prices_clause': WithPricesClause(),
                    'with_search_clause': WithSearchClause(),
                    'with_search_input_clause': WithSearchInputClause(),
                    'with_slots_clause': WithSlotsClause(),
                    'with_seats_clause': WithSeatsClause(),
                    'with_social_venue_clause': WithSocialVenueClause(),
                }
            )
            .with_relations(
                {
                    'found': {
                        'found_locations': [
                            'db_connected',
                            'extracted_filters',
                            {
                                'with_search_clause': 'extracted_search_location',
                                'with_filters_clause': {
                                    'with_prices_clause': 'extracted_filters',
                                    'with_categories_clause': 'extracted_filters',
                                    'with_facilities_clause': 'extracted_filters',
                                    'with_favorites_clause': 'extracted_filters',
                                    'with_features_clause': 'extracted_filters',
                                    'with_search_input_clause': 'extracted_filters',
                                    'with_seats_clause': 'extracted_filters',
                                    'with_configurations_clause': (
                                        'extracted_filters'
                                    ),
                                    'with_slots_clause': 'extracted_filters',
                                    'with_direct_booking_clause': (
                                        'extracted_filters'
                                    ),
                                    'with_social_venue_clause': 'extracted_filters',
                                    'with_post_payment_clause': 'extracted_filters',
                                    'with_collection_clause': 'extracted_filters',
                                },
                            },
                        ],
                        'histogram_constructor': 'found_locations',
                        'similarity_suggestions': [
                            'found_locations',
                            'db_connected',
                            'extracted_filters',
                        ],
                    }
                }
            )
        )
