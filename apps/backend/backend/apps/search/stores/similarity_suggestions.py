"""
backend.apps.search.stores.similarity_suggestions
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.models import SearchSimilaritiesModel
from backend.apps.search.stores.protocols import (
    FoundLocationsProtocol,
    SimilaritySuggestionsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class SimilaritySuggestions(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedFiltersProtocol |
    FoundLocationsProtocol
        -> ( SimilaritySuggestions ) -> SimilaritySuggestionsProtocol
    """

    SQL_FILE_PATH: str = 'apps/search/queries/similarity_suggestions.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_filters: ExtractedFiltersProtocol
    _found_locations: FoundLocationsProtocol

    async def output(self) -> SimilaritySuggestionsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        filters = self._extracted_filters.filters
        hits = self._found_locations.hits
        if hits or not filters.search:
            return SimilaritySuggestionsProtocol(
                similarities=SearchSimilaritiesModel(
                    cities=[],
                    regions=[],
                    spaces=[],
                    venues=[],
                )
            )

        sql_values = self._prepare_sql_values()

        try:
            found_similarities = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not found_similarities:
                return SimilaritySuggestionsProtocol(
                    similarities=SearchSimilaritiesModel(
                        cities=[],
                        regions=[],
                        spaces=[],
                        venues=[],
                    )
                )

            found_similar_cities = set()
            found_similar_regions = set()
            found_similar_spaces = set()
            found_similar_venues = set()
            for similarity in found_similarities:
                if similarity.get('city'):
                    found_similar_cities.add(similarity['city'])
                if similarity.get('region'):
                    found_similar_regions.add(similarity['region'])
                if similarity.get('space'):
                    found_similar_spaces.add(similarity['space'])
                if similarity.get('venue'):
                    found_similar_venues.add(similarity['venue'])

            return SimilaritySuggestionsProtocol(
                similarities=SearchSimilaritiesModel(
                    cities=list(found_similar_cities),
                    regions=list(found_similar_regions),
                    spaces=list(found_similar_spaces),
                    venues=list(found_similar_venues),
                )
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        search_query = funcs.cast(
            self._extracted_filters.filters.search, 'varchar'
        )

        return {
            'search_query': search_query,
        }
