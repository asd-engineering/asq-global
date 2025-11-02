"""
backend.apps.venue.stores.all_venues
"""
from typing import Any, Dict

from buildpg import funcs, V

from backend.apps.account.models import AccountModel
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionIdProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.venue.models import VenueModel
from backend.apps.venue.stores.protocols import VenuesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllAccountVenues(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( AllAccountVenues ) -> VenuesProtocol
    """

    SQL_FILE_PATH: str = 'apps/venue/queries/all_venues.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> VenuesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            venues = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return VenuesProtocol(
                venues=[VenueModel(**venue) for venue in venues]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        account_id = account.account_id

        where_clause = funcs.AND(
            V('aor.account_id') == funcs.cast(account_id, 'int'),
            V('v.is_deleted').is_(V('false')),
        )

        return {
            'where': where_clause,
        }


class AllCollectionVenues(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCollectionIdProtocol -> ( AllCollectionVenues ) -> VenuesProtocol
    """

    SQL_FILE_PATH: str = 'apps/venue/queries/all_venues.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_collection_id: ExtractedCollectionIdProtocol

    async def output(self) -> VenuesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            venues = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return VenuesProtocol(
                venues=[VenueModel(**venue) for venue in venues]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        collection_id = self._extracted_collection_id.collection_id
        where_clause = funcs.AND(
            V('c.collection_id') == funcs.cast(collection_id, 'int'),
            V('v.is_active').is_(V('true')),
            V('s.is_active').is_(V('true')),
            V('v.is_deleted').is_(V('false')),
        )

        return {
            'where': where_clause,
        }
