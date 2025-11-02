"""
backend.apps.location.stores.all_popular_locations
"""

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.location.stores.protocols import AllPopularLocationsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllPopularLocations(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( AllPopularLocations ) -> AllPopularLocationsProtocol
    """

    SQL_FILE_PATH: str = 'apps/location/queries/all_popular_locations.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> AllPopularLocationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            result = await self.run_query('fetchrow_b')
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return AllPopularLocationsProtocol(
                cities=result['cities'] if result.get('cities') else [],
                regions=result['regions'] if result.get('regions') else [],
            )
