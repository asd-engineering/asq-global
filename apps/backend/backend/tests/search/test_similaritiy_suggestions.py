"""
backend.tests.search.test_similarity_suggestions
"""

import pytest

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.with_search_input_clause import (
    WithSearchInputClause,
)
from backend.apps.search.search.protocols import SearchClauseProtocol
from backend.apps.search.stores.found_locations import FoundLocations
from backend.apps.search.stores.protocols import (
    SimilaritySuggestionsProtocol,
)
from backend.apps.search.stores.similarity_suggestions import (
    SimilaritySuggestions,
)
from backend.apps.search.validators.models import FiltersModel
from backend.main import settings


@pytest.mark.asyncio
class TestSimilaritySuggestions:
    @staticmethod
    async def _get_found_locations_protocol(
        db_protocol_rollback, extracted_filters_protocol, request
    ):
        found_spaces = FoundLocations(request=request)
        found_spaces.input(db_protocol_rollback)
        filter_ = WithSearchInputClause()
        filter_.input(extracted_filters_protocol)
        with_filters_clause_protocol = await filter_.output()
        found_spaces.input(with_filters_clause_protocol)
        found_spaces.input(
            SearchClauseProtocol(
                longitude=None,
                latitude=None,
                distance=settings.SEARCH_DISTANCE,
            )
        )
        found_spaces.input(extracted_filters_protocol)
        return await found_spaces.output()

    @staticmethod
    async def _get_extracted_filters_protocol(conn, test_case):
        search_query = None
        expected_suggestion = None

        if test_case == 'has_no_similarities':
            search_query = 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'
        elif test_case == 'has_city_similarities':
            search_query = 'Amstrdm'
            expected_suggestion = 'Amsterdam'
        elif test_case == 'has_region_similarities':
            search_query = 'noord bobl'
            expected_suggestion = 'Noord-Holland'
        elif test_case == 'has_locations_similarities':
            venue_name = await conn.fetchval(
                """
                select  s.venue_name
                from    search_data s
                order   by random()
                limit   1;
                """
            )
            new_venue_name = 'Location'
            await conn.execute(
                """
                update  venue v
                set     venue_name = $1
                where   v.venue_name = $2;
                """,
                new_venue_name,
                venue_name,
            )
            assert venue_name
            expected_suggestion = new_venue_name
            search_query = 'Locatn'
        elif test_case == 'has_spaces_similarities':
            space_name = await conn.fetchval(
                """
                select  s.internal_name
                from    search_data s
                order   by random()
                limit   1;
                """
            )
            new_space_name = 'Location'
            await conn.execute(
                """
                update  "space" s
                set     internal_name = $1
                where   s.internal_name = $2;
                """,
                new_space_name,
                space_name,
            )
            assert space_name
            expected_suggestion = new_space_name
            search_query = 'Locatn'

        return (
            ExtractedFiltersProtocol(
                filters=FiltersModel(search=search_query)
            ),
            expected_suggestion,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_hits_with_no_search_query',
            'has_no_similarities',
            'has_city_similarities',
            'has_locations_similarities',
            'has_spaces_similarities',
            'has_region_similarities',
        ],
    )
    async def test_similarity_suggestions(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SimilaritySuggestions()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        (
            extracted_filters_protocol,
            expected_suggestion,
        ) = await self._get_extracted_filters_protocol(conn, test_case)
        store.input(extracted_filters_protocol)
        assert not store.is_active()

        found_locations_protocol = await self._get_found_locations_protocol(
            db_protocol_rollback,
            extracted_filters_protocol,
            mocked_aiohttp_request,
        )
        store.input(found_locations_protocol)
        assert store.is_active()

        if test_case == 'has_hits_with_no_search_query':
            assert found_locations_protocol.hits
        else:
            assert not found_locations_protocol.hits

        result = await store.output()
        assert isinstance(result, SimilaritySuggestionsProtocol)
        if test_case in (
            'has_hits_with_no_search_query',
            'has_no_similarities',
        ):
            assert not result.similarities.cities
            assert not result.similarities.spaces
            assert not result.similarities.venues
        elif test_case == 'has_city_similarities':
            assert result.similarities.cities
            assert expected_suggestion in result.similarities.cities
        elif test_case == 'has_region_similarities':
            assert result.similarities.regions
            assert expected_suggestion in result.similarities.regions
        elif test_case == 'has_locations_similarities':
            assert result.similarities.venues
            assert expected_suggestion in result.similarities.venues
        else:
            assert result.similarities.spaces
            assert expected_suggestion in result.similarities.spaces
