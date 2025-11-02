"""
backend.apps.space.stores.specific_space
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.slug.validators.protocols import SlugLevelsProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _SpecificSpace(Flowable, SQLReadingMixin):
    """
    ExtractedAccountIdProtocol |
    DBConnectedProtocol -> ( _SpecificSpace ) -> SpaceProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/specific_space.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol

    async def output(self) -> SpaceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._is_ready():
            return SpaceProtocol(space=None)

        sql_values = self._prepare_sql_values()
        identifier = sql_values.pop('identifier', None)

        try:
            space = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_meta={
                    'identifier': identifier,
                },
                error_text=str(exc),
            ) from exc
        else:
            if space is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'identifier': identifier,
                    },
                )
            return SpaceProtocol(space=SpaceModel(**space))

    def _is_ready(self) -> bool:
        """
        Check readiness of the inputs
        """

        raise NotImplementedError()

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class SpecificSpaceById(_SpecificSpace):
    """
    ExtractedSpaceIdProtocol -> ( SpecificSpaceById ) -> SpaceProtocol
    """

    # Inputs
    _extracted_space_id: ExtractedSpaceIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        only_advertised_prices = funcs.cast(False, 'boolean')
        where_clause = funcs.AND(
            V('s.space_id') == self._extracted_space_id.space_id,
            V('s.is_deleted').is_(V('false')),
        )

        return {
            'account_id': account_id,
            'identifier': self._extracted_space_id.space_id,
            'only_advertised_prices': only_advertised_prices,
            'where': where_clause,
        }

    def _is_ready(self) -> bool:
        """
        Check readiness of the inputs
        """

        return hasattr(self, '_extracted_space_id') and bool(
            self._extracted_space_id.space_id
        )


class SpecificSpaceByBooking(_SpecificSpace):
    """
    BookingProtocol -> ( SpecificSpaceByBooking ) -> SpaceProtocol
    """

    # Inputs
    _booking: BookingProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        only_advertised_prices = funcs.cast(False, 'boolean')
        where_clause = funcs.AND(
            V('s.space_id') == self._booking.booking.space_id,
            V('s.is_deleted').is_(V('false')),
        )

        return {
            'account_id': account_id,
            'identifier': self._booking.booking.space_id,
            'only_advertised_prices': only_advertised_prices,
            'where': where_clause,
        }

    def _is_ready(self) -> bool:
        """
        Check readiness of the inputs
        """

        return hasattr(self, '_booking') and bool(
            self._booking.booking.space_id
        )


class SpecificSpaceBySlug(_SpecificSpace):
    """
    SlugLevelsProtocol |
    ExtractedAccountIdProtocol -> ( SpecificSpaceBySlug ) -> SpaceProtocol
    """

    # Inputs
    _slug_levels: SlugLevelsProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        only_advertised_prices = funcs.cast(True, 'boolean')
        space_reference = self._slug_levels.slug.space_reference
        venue_hash = self._slug_levels.slug.venue_hash
        venue_slug = self._slug_levels.slug.venue_slug
        space_url = f'/{venue_hash}/{venue_slug}/{space_reference}'
        where_clause = V('s.space_url') == funcs.cast(space_url, 'varchar')

        return {
            'account_id': account_id,
            'identifier': space_url,
            'only_advertised_prices': only_advertised_prices,
            'where': where_clause,
        }

    def _is_ready(self) -> bool:
        """
        Check readiness of the inputs
        """
        return (
            hasattr(self, '_slug_levels')
            and bool(self._slug_levels.slug.venue_hash)
            and bool(self._slug_levels.slug.space_reference)
        )


class SpecificCalendarSpace(_SpecificSpace):
    """
    ExtractedCalendarRequestFieldsProtocol -> ( SpecificCalendarSpace ) -> SpaceProtocol
    """

    # Inputs
    _request_fields: ExtractedCalendarRequestFieldsProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        only_advertised_prices = funcs.cast(False, 'boolean')
        space_id = funcs.cast(
            self._request_fields.calendar_request_fields.space_id, 'int'
        )
        where_clause = funcs.AND(
            V('s.space_id') == space_id,
            V('s.is_deleted').is_(V('false')),
        )

        return {
            'account_id': account_id,
            'identifier': space_id,
            'only_advertised_prices': only_advertised_prices,
            'where': where_clause,
        }

    def _is_ready(self) -> bool:
        """
        Check readiness of the inputs
        """

        return hasattr(self, '_request_fields') and bool(
            self._request_fields.calendar_request_fields.space_id
        )
