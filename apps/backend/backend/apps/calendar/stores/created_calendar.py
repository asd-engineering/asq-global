"""
backend.apps.calendar.stores.created_calendar
"""

import functools
from typing import Any, Dict

import asyncio
import jwt
from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.models import CalendarModel
from backend.apps.calendar.stores.protocols import (
    CalendarProtocol,
    CalendarsProtocol,
    CalendarClientProtocol,
)
from backend.apps.calendar.types import CalendarProviderType
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedCalendar(Flowable, SQLReadingMixin):
    """
    CalendarClientProtocol |
    DBConnectedProtocol |
    ExtractedCalendarRequestFieldsProtocol |
    SpaceProtocol |
    CalendarsProtocol -> (
        CreatedCalendar
    ) -> CalendarProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/upsert_space_calendar.sql'

    # Inputs
    _calendar_client: CalendarClientProtocol
    _calendars: CalendarsProtocol
    _db_connected: DBConnectedProtocol
    _extracted_calendar_request_fields: ExtractedCalendarRequestFieldsProtocol
    _space: SpaceProtocol

    async def output(self) -> CalendarProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if settings.CRONOFY_DISABLED:
            return CalendarProtocol(calendar=None)

        new_calendar_name = f'#WM - {self._space.space.space_name}'
        selected_provider_name = await self._get_provider_name(
            self._extracted_calendar_request_fields.calendar_request_fields.state_token
        )
        account_profile_id = None
        calendars = self._calendars.calendars
        active_calendars = [
            calendar
            for calendar in calendars
            if not calendar.calendar_deleted and not calendar.calendar_readonly
        ]

        try:
            for calendar in active_calendars:
                if (
                    calendar.calendar_name
                    == f'#WM - {self._space.space.space_name}'
                    and calendar.provider_name == selected_provider_name
                ):
                    # upsert new calendar to the database
                    new_external_calendar = calendar
                    new_calendar = await self._upsert_space_calendar_record(
                        new_external_calendar,
                        new_calendar_name,
                    )
                    return CalendarProtocol(
                        calendar=CalendarModel(**new_calendar)
                    )

                if calendar.provider_name == selected_provider_name:
                    account_profile_id = calendar.profile_id
        except Exception as exc:
            logger.error(
                f'Error in creating new calendar\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_type=exceptions.ErrorTypes.SYSTEM,
            ) from exc

        if not account_profile_id:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text='Failed to get the profile_id from Cronofy API',
                error_type=exceptions.ErrorTypes.VALIDATION,
            )

        # create new external calendar
        new_external_calendar = await self._create_new_external_calendar(
            account_profile_id, new_calendar_name
        )

        # upsert new calendar to the database
        new_calendar = await self._upsert_space_calendar_record(
            new_external_calendar, new_calendar_name
        )

        return CalendarProtocol(calendar=CalendarModel(**new_calendar))

    async def _upsert_space_calendar_record(
        self, calendar: CalendarModel, calendar_name: str
    ) -> Dict[str, Any]:
        """
        Upsert the new calendar details to the `space_calendar` table.
        """

        sql_values = self._prepare_sql_values(calendar, calendar_name)

        try:
            created_calendar = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': sql_values.get('account_id'),
                    'space_id': self._space.space.space_id,
                    'provider_name': calendar.provider_name,
                },
                error_type=exceptions.ErrorTypes.VALIDATION,
                error_key='calendar.space_already_linked',
            ) from exc
        else:
            created_calendar = dict(created_calendar)
            created_calendar['profile_name'] = calendar.profile_name
            return created_calendar

    async def _create_new_external_calendar(
        self, profile_id: str, calendar_name: str
    ) -> CalendarModel:
        """
        Create new external calendar.
        """

        client = self._calendar_client.client
        loop = asyncio.get_event_loop()

        try:
            calendar = await loop.run_in_executor(
                None,
                functools.partial(
                    client.create_calendar,
                    profile_id=profile_id,
                    calendar_name=calendar_name,
                ),
            )
        except Exception as exc:
            logger.error(
                f'Error in creating new external calendar\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_type=exceptions.ErrorTypes.SYSTEM,
            ) from exc
        else:
            return CalendarModel.model_validate(calendar.get('calendar', {}))

    async def _get_provider_name(
        self, state_token: str
    ) -> CalendarProviderType:
        """
        Decode state JWT token and get the provider name.
        """

        if not state_token:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text='State token is not provided',
                error_type=exceptions.ErrorTypes.VALIDATION,
            )

        state = jwt.decode(
            state_token, settings.CALENDAR_STATE_SECRET, algorithms=['HS256']
        )
        if provider_name := state.get('provider_name'):
            return provider_name

        raise exceptions.RecordCreatingError(
            entity=self.__class__.__name__,
            error_text='Calendar provider name is not provided in the state token',
            error_type=exceptions.ErrorTypes.VALIDATION,
        )

    def _prepare_sql_values(
        self, calendar: CalendarModel, calendar_name: str
    ) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        account_id = funcs.cast(account.account_id, 'int')
        space_id = funcs.cast(self._space.space.space_id, 'int')
        calendar_id = funcs.cast(calendar.calendar_id, 'varchar')
        calendar_name = funcs.cast(calendar_name, 'varchar')
        profile_id = funcs.cast(calendar.profile_id, 'varchar')
        is_synchronized = funcs.cast(True, 'boolean')
        provider_name = funcs.cast(calendar.provider_name, 'varchar')
        is_new = funcs.cast(True, 'boolean')

        return {
            'account_id': account_id,
            'calendar_id': calendar_id,
            'calendar_name': calendar_name,
            'is_new': is_new,
            'is_synchronized': is_synchronized,
            'profile_id': profile_id,
            'provider_name': provider_name,
            'space_id': space_id,
        }


class CreatedAccountSpaceCalendar(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCalendarRequestFieldsProtocol |
    CalendarProtocol -> (
        CreatedAccountSpaceCalendar
    ) -> CalendarProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/upsert_space_calendar.sql'

    # Inputs
    _calendar: CalendarProtocol
    _db_connected: DBConnectedProtocol
    _extracted_calendar_request_fields: ExtractedCalendarRequestFieldsProtocol

    async def output(self) -> CalendarProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            created_space_calendar = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': sql_values.get('account_id'),
                    'space_id': self._extracted_calendar_request_fields.calendar_request_fields.space_id,
                },
            ) from exc
        else:
            return CalendarProtocol(
                calendar=CalendarModel(**created_space_calendar)
                if created_space_calendar
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        account_id = funcs.cast(account.account_id, 'int')
        space_id = funcs.cast(
            self._extracted_calendar_request_fields.calendar_request_fields.space_id,
            'int',
        )
        calendar_id = funcs.cast(
            self._calendar.calendar.calendar_id, 'varchar'
        )
        calendar_name = funcs.cast(
            self._calendar.calendar.calendar_name, 'varchar'
        )
        profile_id = funcs.cast(self._calendar.calendar.profile_id, 'varchar')
        is_synchronized = funcs.cast(True, 'boolean')
        provider_name = funcs.cast(
            self._calendar.calendar.provider_name, 'varchar'
        )
        is_new = funcs.cast(False, 'boolean')

        return {
            'account_id': account_id,
            'calendar_id': calendar_id,
            'calendar_name': calendar_name,
            'is_new': is_new,
            'is_synchronized': is_synchronized,
            'profile_id': profile_id,
            'provider_name': provider_name,
            'space_id': space_id,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if (
            not self._extracted_calendar_request_fields.calendar_request_fields.space_id
            or not self._calendar.calendar
        ):
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text='Space ID or Calendar ID are not provided',
                error_meta={
                    'calendar': self._calendar.calendar,
                    'space_id': self._extracted_calendar_request_fields.calendar_request_fields.space_id,
                },
            )
