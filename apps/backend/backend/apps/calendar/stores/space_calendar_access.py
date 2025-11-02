"""
backend.apps.calendar.stores.space_calendar_access
"""

from typing import Any, Dict

from buildpg import V, Values, funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.stores.protocols import (
    SingleSpaceCalendarAccessProtocol,
    MultipleSpaceCalendarAccessProtocol,
)
from backend.apps.calendar.validators.models import SpaceCalendarAccessModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class SingleSpaceCalendarAccess(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCalendarRequestFieldsProtocol -> (
        SingleSpaceCalendarAccess
    ) -> SingleSpaceCalendarAccessProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/calendar/queries/fetch_space_calendar_access.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_calendar_request_fields: ExtractedCalendarRequestFieldsProtocol

    async def output(self) -> SingleSpaceCalendarAccessProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account: AccountModel = self._request.get('account')
        if (
            not account
            or not self._extracted_calendar_request_fields.calendar_request_fields.space_id
        ):
            return SingleSpaceCalendarAccessProtocol(
                access_details=SpaceCalendarAccessModel()
            )

        sql_values = self._prepare_sql_values()
        account_id = sql_values.pop('account_id')

        try:
            access_details = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': account_id,
                    'space_id': self._extracted_calendar_request_fields.calendar_request_fields.space_id,
                },
            ) from exc
        else:
            return SingleSpaceCalendarAccessProtocol(
                access_details=SpaceCalendarAccessModel(**access_details)
                if access_details
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        where_clause = funcs.AND(
            V('sca.account_id') == funcs.cast(account.account_id, 'int'),
            V('sca.space_id')
            == funcs.cast(
                self._extracted_calendar_request_fields.calendar_request_fields.space_id,
                'int',
            ),
        )

        return {
            'account_id': account.account_id,
            'where': where_clause,
        }


class MultipleSpaceCalendarAccess(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    BookingProtocol |
    SpacesAvailabilityProtocol |
    AccountProtocol -> (
        MultipleSpaceCalendarAccess
    ) -> MultipleSpaceCalendarAccessProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/calendar/queries/fetch_space_calendar_access.sql'
    )

    # Inputs
    _account: AccountProtocol
    _booking: BookingProtocol
    _db_connected: DBConnectedProtocol
    _spaces_availability: SpacesAvailabilityProtocol

    # State
    _raise_error: bool

    def __init__(self, raise_error: bool = True):
        """
        Producing strongly typed output for other step-components
        """

        super().__init__()
        self._raise_error = raise_error

    def is_active(self) -> bool:
        """
        Define the component readiness condition.
        """

        return hasattr(self, '_db_connected') and (
            hasattr(self, '_booking')
            or hasattr(self, '_spaces_availability')
            or hasattr(self, '_account')
        )

    async def output(self) -> MultipleSpaceCalendarAccessProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if hasattr(self, '_booking'):
            if not self._booking.booking:
                # space calendar access details can not be fetched
                return MultipleSpaceCalendarAccessProtocol(access_details=[])
        elif hasattr(self, '_account'):
            if not self._account.account:
                # space calendar access details can not be fetched
                return MultipleSpaceCalendarAccessProtocol(access_details=[])
        else:
            space_ids = [
                availability.space_id
                for availability in self._spaces_availability.spaces_availability
            ]
            if not space_ids:
                # space calendar access details can not be fetched
                return MultipleSpaceCalendarAccessProtocol(access_details=[])

        sql_values = self._prepare_sql_values()

        try:
            access_details = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            logger.error(
                f'Error accessing multiple space calendars\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )

            if self._raise_error:
                raise exceptions.RecordReadingError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
            else:
                return MultipleSpaceCalendarAccessProtocol(access_details=[])
        else:
            return MultipleSpaceCalendarAccessProtocol(
                access_details=[
                    SpaceCalendarAccessModel(**details)
                    for details in access_details
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if hasattr(self, '_booking'):
            where_clause = V('b.booking_id') == funcs.cast(
                self._booking.booking.booking_id, 'int'
            )
        elif hasattr(self, '_account'):
            where_clause = V('a.account_id') == funcs.cast(
                self._account.account.account_id, 'int'
            )
        else:
            space_ids = [
                availability.space_id
                for availability in self._spaces_availability.spaces_availability
            ]
            if space_ids:
                where_clause = V('s.space_id').in_(Values(*space_ids))
            else:
                where_clause = None

        return {
            'where': where_clause,
        }
