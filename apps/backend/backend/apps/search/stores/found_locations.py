"""
backend.apps.search.stores.found_locations
"""

from typing import Any, Dict, Optional

from buildpg import funcs, V
from buildpg.clauses import Where

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.apps.search.search.protocols import SearchClauseProtocol
from backend.apps.search.stores.protocols import FoundLocationsProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class FoundLocations(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    SearchClauseProtocol |
    FilterClauseProtocol |
    ExtractedFiltersProtocol -> ( FoundLocations ) -> FoundLocationsProtocol
    """

    SQL_FILE_PATH: str = 'apps/search/queries/found_locations.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _filters: ExtractedFiltersProtocol
    _filters_clause: FilterClauseProtocol
    _search_clause: SearchClauseProtocol

    async def output(self) -> FoundLocationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            found_locations = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return FoundLocationsProtocol(
                hits=[dict(location) for location in found_locations]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: Optional[AccountModel] = self._request.get('account')
        account_id = funcs.cast(
            account.account_id if account else None,
            'int',
        )
        booking_end = funcs.cast(self._filters.filters.slot_to, 'timestamp')
        booking_start = funcs.cast(
            self._filters.filters.slot_from, 'timestamp'
        )
        distance = funcs.cast(self._search_clause.distance, 'int')
        latitude = funcs.cast(self._search_clause.latitude, 'float8')
        longitude = funcs.cast(self._search_clause.longitude, 'float8')
        tag = funcs.cast(self._filters.filters.tag, 'varchar')
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        if self._filters.filters.has_distance_disabled or (
            self._filters.filters.search
            and not self._search_clause.latitude
            and not self._search_clause.longitude
        ):
            # if only `search` provided, do not apply distance and coordinates filter
            distance = funcs.cast(None, 'int')
            latitude = funcs.cast(None, 'float8')
            longitude = funcs.cast(None, 'float8')

        if (
            not self._filters.filters.search
            and not self._search_clause.latitude
            and not self._search_clause.longitude
        ):
            # global country search without distance radius filter
            distance = funcs.cast(None, 'int')
            latitude = funcs.cast(52.2129919, 'float8')  # default NL latitude
            longitude = funcs.cast(5.2793703, 'float8')  # default NL longitude

        search = V('true')
        search_by_filters = Where(search)

        if self._filters_clause.is_specified:
            if self._filters_clause.where_clause is not None:
                search_by_filters = Where(
                    search & self._filters_clause.where_clause
                )

            if self._filters_clause.join_clause is not None:
                search_by_filters = (
                    self._filters_clause.join_clause + search_by_filters
                )

        return {
            'account_id': account_id,
            'booking_end': booking_end,
            'booking_start': booking_start,
            'distance': distance,
            'latitude': latitude,
            'longitude': longitude,
            'search_by_filters': search_by_filters,
            'tag': tag,
            'timezone': timezone,
        }
