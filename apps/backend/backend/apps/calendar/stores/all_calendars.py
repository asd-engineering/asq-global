"""
backend.apps.calendar.stores.all_calendars
"""

from typing import List, Any, Dict

import asyncio

from buildpg import clauses, V, Values, Empty, funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.base.protocols import IntroProtocol
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.models import CalendarModel
from backend.apps.calendar.stores.protocols import (
    CalendarsProtocol,
    CalendarClientProtocol,
    CalendarClientsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class AllSpaceCalendars(Flowable, SQLReadingMixin):
    """
    ExtractedSpaceIdProtocol |
    DBConnectedProtocol -> (
        AllSpaceCalendars
    ) -> CalendarsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/all_space_calendars.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> CalendarsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._request.get('account')
            or not self._extracted_space_id.space_id
        ):
            return CalendarsProtocol(calendars=[])

        sql_values = self._prepare_sql_values()
        account_id = sql_values.pop('account_id')

        try:
            calendars = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': account_id,
                    'space_id': self._extracted_space_id.space_id,
                },
            ) from exc
        else:
            return CalendarsProtocol(
                calendars=[CalendarModel(**calendar) for calendar in calendars]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        left_join = Empty()
        order_by = clauses.OrderBy(
            V('sc.is_synchronized').desc(), V('sc.ts_updated').desc()
        )
        account: AccountModel = self._request.get('account')
        where_clause = funcs.AND(
            V('a.account_id') == funcs.cast(account.account_id, 'int'),
            V('s.space_id')
            == funcs.cast(self._extracted_space_id.space_id, 'int'),
        )

        return {
            'account_id': account.account_id,
            'left_join': left_join,
            'order_by': order_by,
            'where': where_clause,
        }


class AllCalendarsByBookingId(Flowable, SQLReadingMixin):
    """
    BookingProtocol |
    DBConnectedProtocol -> (
        AllCalendarsByBookingId
    ) -> CalendarsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/all_space_calendars.sql'

    # Inputs
    _booking: BookingProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> CalendarsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._booking.booking:
            return CalendarsProtocol(calendars=[])

        sql_values = self._prepare_sql_values()

        try:
            calendars = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'booking_id': self._booking.booking.booking_id},
            ) from exc
        else:
            return CalendarsProtocol(
                calendars=[CalendarModel(**calendar) for calendar in calendars]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        left_join = clauses.LeftJoin(
            V('booking').as_('b'), V('b.space_id') == V('s.space_id')
        )
        order_by = clauses.OrderBy('sc.space_calendar_id')
        where_clause = funcs.AND(
            V('b.booking_id')
            == funcs.cast(self._booking.booking.booking_id, 'int'),
            V('sc.is_synchronized').is_(V('true')),
        )

        return {
            'left_join': left_join,
            'order_by': order_by,
            'where': where_clause,
        }


class AllCalendarsBySpaceIds(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    SpacesAvailabilityProtocol -> (
        AllCalendarsBySpaceIds
    ) -> CalendarsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/all_space_calendars.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _intro: IntroProtocol
    _spaces_availability: SpacesAvailabilityProtocol

    def is_active(self) -> bool:
        """
        Define the component readiness.
        """

        return hasattr(self, '_db_connected') and hasattr(
            self, '_spaces_availability'
        )

    async def output(self) -> CalendarsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        space_ids = [
            availability.space_id
            for availability in self._spaces_availability.spaces_availability
        ]
        if not space_ids:
            return CalendarsProtocol(calendars=[])

        sql_values = self._prepare_sql_values(space_ids)

        try:
            calendars = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'space_ids': space_ids},
            ) from exc
        else:
            return CalendarsProtocol(
                calendars=[CalendarModel(**calendar) for calendar in calendars]
            )

    @staticmethod
    def _prepare_sql_values(space_ids: List[int]) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        left_join = Empty()
        order_by = clauses.OrderBy('sc.space_calendar_id')
        where_clause = funcs.AND(
            V('s.space_id').in_(Values(*space_ids)),
            V('sc.is_synchronized').is_(V('true')),
        )

        return {
            'left_join': left_join,
            'order_by': order_by,
            'where': where_clause,
        }


class AllAccountCalendars(Flowable, SQLReadingMixin):
    """
    AccountProtocol |
    DBConnectedProtocol -> (
        AllAccountCalendars
    ) -> CalendarsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/all_space_calendars.sql'

    # Inputs
    _extracted_account: AccountProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> CalendarsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_account.account:
            return CalendarsProtocol(calendars=[])

        sql_values = self._prepare_sql_values()

        try:
            calendars = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            logger.error(
                f'Error reading calendars for account {self._extracted_account.account.account_id}\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            calendars = []
        else:
            return CalendarsProtocol(
                calendars=[CalendarModel(**calendar) for calendar in calendars]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        left_join = Empty()
        order_by = clauses.OrderBy('sc.space_calendar_id')
        where_clause = funcs.AND(
            V('a.account_id')
            == funcs.cast(self._extracted_account.account.account_id, 'int'),
            V('sc.is_deleted').is_(V('false')),
            V('sc.is_synchronized').is_(V('true')),
        )

        return {
            'left_join': left_join,
            'order_by': order_by,
            'where': where_clause,
        }


class AllExternalCalendars(Flowable):
    """
    CalendarClientProtocol |
    CalendarClientsProtocol -> (
        AllExternalCalendars
    ) -> CalendarsProtocol
    """

    # Inputs
    _calendar_client: CalendarClientProtocol
    _calendar_clients: CalendarClientsProtocol

    # State
    _raise_error: bool

    def __init__(self, raise_error: bool = True, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._raise_error = raise_error

    def is_active(self) -> bool:
        """
        Define the component readiness.
        """

        return hasattr(self, '_calendar_client') or hasattr(
            self, '_calendar_clients'
        )

    async def output(self) -> CalendarsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        calendars_result_list = []
        loop = asyncio.get_event_loop()

        if hasattr(self, '_calendar_client'):
            client = self._calendar_client.client
            clients = [client]
        else:
            clients = [
                client.client for client in self._calendar_clients.clients
            ]

        for client in clients:
            try:
                calendars = await loop.run_in_executor(
                    None,
                    client.list_calendars,
                )
                calendars_result_list.extend(calendars)
            except Exception as exc:
                logger.error(
                    f'Error reading all external calendars\n'
                    f'Component: {self.__class__.__name__}\n'
                    f'Error: {str(exc)}'
                )

                if self._raise_error:
                    raise exceptions.FailedServiceCallError(
                        entity=self.__class__.__name__,
                        error_text=str(exc),
                        error_type=exceptions.ErrorTypes.SYSTEM,
                    ) from exc

        return CalendarsProtocol(calendars=calendars_result_list)


class AllExternalCalendarsByProviderName(Flowable, SQLReadingMixin):
    """
    CalendarClientProtocol |
    ExtractedCalendarRequestFieldsProtocol |
    DBConnectedProtocol -> (
        AllExternalCalendarsByProviderName
    ) -> CalendarsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/all_space_calendars.sql'

    # Inputs
    _calendar_client: CalendarClientProtocol
    _db_connected: DBConnectedProtocol
    _extracted_calendar_request_fields: ExtractedCalendarRequestFieldsProtocol

    async def output(self) -> CalendarsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        loop = asyncio.get_event_loop()

        self._validate()

        try:
            calendars = await loop.run_in_executor(
                None,
                self._calendar_client.client.list_calendars,
            )
        except Exception as exc:
            logger.error(
                f'Error reading all external calendars\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_type=exceptions.ErrorTypes.SYSTEM,
            ) from exc
        else:
            filtered_calendars = await self._filter_calendars(calendars)
            return CalendarsProtocol(calendars=filtered_calendars)

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._calendar_client.client.auth.access_token:
            logger.error(
                f'Error reading all external calendars\n'
                f'Component: {self.__class__.__name__}\n'
                'Error: Access token is missing'
            )
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_text='Access token is missing or invalid',
                error_type=exceptions.ErrorTypes.SYSTEM,
            )

    @staticmethod
    def _prepare_sql_values() -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        left_join = Empty()
        order_by = Empty()
        where_clause = V('true')  # all records

        return {
            'left_join': left_join,
            'order_by': order_by,
            'where': where_clause,
        }

    async def _filter_calendars(
        self, calendars: List[Dict[str, Any]]
    ) -> List[CalendarModel]:
        """
        Filter calendars by provider name. Only calendars related to the provided calendar provider are returned.
        E.x., only Google calendars or only Outlook calendars.
        Only active (not deleted) calendars are returned.
        If the calendar-space record already exists in the database it also gets filtered out if belongs to another
        space (no possibility to sync space to another space calendar).
        """

        provider_name = (
            self._extracted_calendar_request_fields.calendar_request_fields.provider_name
        )
        if not provider_name:
            raise exceptions.RecordReadingError(
                entity='calendar',
                error_text='Calendar provider name is not provided',
                error_type=exceptions.ErrorTypes.VALIDATION,
            )

        space_id = (
            self._extracted_calendar_request_fields.calendar_request_fields.space_id
        )
        if not space_id:
            raise exceptions.RecordReadingError(
                entity='calendar',
                error_text='Space ID is not provided for the external calendars filter',
                error_type=exceptions.ErrorTypes.VALIDATION,
            )

        sql_values = self._prepare_sql_values()

        try:
            all_calendar_records = await self.run_query(
                'fetch_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'space_id': space_id},
            ) from exc
        else:
            existing_calendar_space_map = {
                calendar.get('calendar_id'): calendar.get('space_id')
                for calendar in all_calendar_records
            }

        # filter active (not deleted) calendars by provider name
        filtered_calendars = [
            calendar
            for calendar in calendars
            if calendar.get('provider_name') == provider_name
            and not calendar.get('calendar_deleted')
        ]

        # exclude external calendars which were previously synchronized with another space
        for calendar in filtered_calendars:
            calendar_id = calendar.get('calendar_id')
            found_existing_map_record = existing_calendar_space_map.get(
                calendar_id
            )
            if (
                found_existing_map_record is not None
                and found_existing_map_record != space_id
            ):
                filtered_calendars.remove(calendar)

        return filtered_calendars
