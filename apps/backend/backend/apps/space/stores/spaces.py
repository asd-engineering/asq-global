"""
backend.apps.space.stores.spaces
"""

from typing import Any, Dict

from asyncpg.exceptions import NoDataFoundError
from buildpg import V, funcs
from buildpg import Values

from backend.apps.account.models import AccountModel
from backend.apps.base.extractors.protocols import ExtractedPaginationProtocol
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionIdProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceIdsProtocol,
    ExtractedSpaceSlugsProtocol,
    ExtractedVenueSpacesRequestProtocol,
)
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import (
    SpacesProtocol,
    CollectionSpacesProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpacesById(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdsProtocol -> ( SpacesById ) -> SpacesProtocol
    """

    # Using the same SQL as for retrieving a specific space, but with an
    # indication IN operator in the WHERE clause
    SQL_FILE_PATH = 'apps/space/queries/specific_space.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_ids: ExtractedSpaceIdsProtocol

    async def output(self) -> SpacesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            spaces = await self.run_query('fetch_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={
                    'space_ids': self._extracted_space_ids.space_ids or [0]
                },
            ) from exc
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpacesProtocol(
                spaces=[SpaceModel(**space) for space in spaces]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(None, 'int')
        only_advertised_prices = funcs.cast(False, 'boolean')

        # Default [0] is for the 'no space IDs specified' case
        space_ids = self._extracted_space_ids.space_ids or [0]
        where_clause = V('s.space_id').in_(Values(*space_ids))

        return {
            'account_id': account_id,
            'only_advertised_prices': only_advertised_prices,
            'where': where_clause,
        }


class SpacesBySlug(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceSlugsProtocol -> ( SpacesBySlug ) -> SpacesProtocol
    """

    SQL_FILE_PATH = 'apps/space/queries/specific_space.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_slugs: ExtractedSpaceSlugsProtocol

    async def output(self) -> SpacesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        space_slugs = self._extracted_space_slugs.space_slugs
        if not space_slugs:
            return SpacesProtocol(spaces=[])

        try:
            sql_values = self._prepare_sql_values()
        except ValueError:
            return SpacesProtocol(spaces=[])

        try:
            spaces = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpacesProtocol(
                spaces=[SpaceModel(**space) for space in spaces]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(None, 'int')
        only_advertised_prices = funcs.cast(True, 'boolean')
        space_slugs = self._extracted_space_slugs.space_slugs
        where_clause = V('s.space_url').in_(Values(*space_slugs))

        return {
            'account_id': account_id,
            'only_advertised_prices': only_advertised_prices,
            'where': where_clause,
        }


class AllVenueSpaces(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol |
    ExtractedVenueSpacesRequestProtocol -> ( AllVenueSpaces ) -> SpacesProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/all_venue_spaces.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol
    _extracted_venue_spaces: ExtractedVenueSpacesRequestProtocol

    def is_active(self) -> bool:
        """
        Define the component readiness condition.
        """

        return hasattr(self, '_db_connected') and (
            hasattr(self, '_extracted_venue_spaces')
            or hasattr(self, '_extracted_venue_id')
        )

    async def output(self) -> SpacesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        error_payload = sql_values.pop('error_payload')

        try:
            spaces = await self.run_query('fetch_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={error_payload['key']: error_payload['value']},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpacesProtocol(
                spaces=[SpaceModel(**space) for space in spaces]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request['account']
        account_id = funcs.cast(
            account.account_id if account else None, 'int4'
        )
        show_only_active = False
        venue_id = None

        if hasattr(self, '_extracted_venue_id'):
            venue_id = self._extracted_venue_id.venue_id
        elif hasattr(self, '_extracted_venue_spaces'):
            venue_id = self._extracted_venue_spaces.venue_id
            show_only_active = not self._extracted_venue_spaces.show_all_spaces

        if show_only_active:
            show_only_active_clause = V('s.is_active').is_(V('true'))
        else:
            show_only_active_clause = V('true')

        return {
            'account_id': account_id,
            'error_payload': {
                'key': 'venue_id',
                'value': venue_id,
            },
            'show_only_active_clause': show_only_active_clause,
            'venue_id': funcs.cast(venue_id, 'int'),
        }


class AllCollectionSpaces(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCollectionIdProtocol |
    ExtractedVenueIdProtocol |
    ExtractedPaginationProtocol -> (
        AllCollectionSpaces
    ) -> CollectionSpacesProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/all_collection_spaces.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_collection_id: ExtractedCollectionIdProtocol
    _extracted_pagination: ExtractedPaginationProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> CollectionSpacesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            result = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'collection_id': self._extracted_collection_id.collection_id,
                    'venue_id': self._extracted_venue_id.venue_id,
                },
            ) from exc
        else:
            spaces = [
                SpaceModel(**space) for space in (result.get('result') or [])
            ]
            total_pages = result.get('total_pages') or 1

            return CollectionSpacesProtocol(
                result=spaces,
                page=self._extracted_pagination.pagination.page,
                size=self._extracted_pagination.pagination.size,
                total_pages=total_pages,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        page = funcs.cast(self._extracted_pagination.pagination.page, 'int')
        size = funcs.cast(self._extracted_pagination.pagination.size, 'int')

        collection_id = self._extracted_collection_id.collection_id
        venue_id = self._extracted_venue_id.venue_id

        where_clause = funcs.AND(
            V('c.collection_id') == collection_id,
            V('s.is_active').is_(V('true')),
            V('s.is_deleted').is_(V('false')),
        )

        if venue_id:
            where_clause = funcs.AND(
                where_clause,
                V('v.venue_id') == venue_id if venue_id else V('true'),
            )

        return {
            'page': page,
            'size': size,
            'where': where_clause,
        }


class AllActiveSpaces(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( AllActiveSpaces ) -> SpacesProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/all_active_spaces.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    # State
    include_highlighted: bool

    def __init__(self, include_highlighted: bool) -> None:
        """
        Constructor
        """

        super().__init__()
        self.include_highlighted = include_highlighted

    async def output(self) -> SpacesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            spaces = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpacesProtocol(
                spaces=[SpaceModel(**space) for space in spaces]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        include_highlighted = funcs.cast(self.include_highlighted, 'boolean')

        return {
            'include_highlighted': include_highlighted,
        }
