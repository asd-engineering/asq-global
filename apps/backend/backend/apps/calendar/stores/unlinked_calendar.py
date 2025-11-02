"""
backend.apps.calendar.stores.unlinked_calendar
"""

from typing import Any, Dict

from buildpg import funcs, V

from backend.apps.account.models import AccountModel
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.models import CalendarModel
from backend.apps.calendar.stores.protocols import (
    CalendarProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UnlinkedCalendar(Flowable, SQLReadingMixin):
    """
    ExtractedCalendarRequestFieldsProtocol |
    SpaceProtocol |
    DBConnectedProtocol -> (
        UnlinkedCalendar
    ) -> CalendarProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/unlinked_calendar.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_calendar_request_fields: ExtractedCalendarRequestFieldsProtocol
    _space: SpaceProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return (
            hasattr(self, '_extracted_calendar_request_fields')
            or hasattr(self, '_space')
        ) and hasattr(self, '_db_connected')

    async def output(self) -> CalendarProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()

        account: AccountModel = self._request.get('account')
        sql_values = self._prepare_sql_values()
        can_be_unlinked = sql_values.pop('can_be_unlinked')

        if not can_be_unlinked:
            return CalendarProtocol(calendar=None)

        try:
            unlinked_calendar = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': account.account_id,
                    'space_id': self._extracted_calendar_request_fields.calendar_request_fields.space_id,
                },
            ) from exc
        else:
            return CalendarProtocol(
                calendar=CalendarModel(**unlinked_calendar)
                if unlinked_calendar
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        can_be_unlinked = True

        if hasattr(self, '_extracted_calendar_request_fields'):
            space_id = (
                self._extracted_calendar_request_fields.calendar_request_fields.space_id
            )
        else:
            space_id = self._space.space.space_id
            can_be_unlinked = not self._space.space.is_active

        where_clause = funcs.AND(
            V('sca.account_id') == funcs.cast(account.account_id, 'int'),
            V('sc.space_id') == funcs.cast(space_id, 'int'),
            V('sc.is_synchronized').is_(V('true')),
        )
        is_synchronized = funcs.cast(False, 'boolean')

        return {
            'can_be_unlinked': can_be_unlinked,
            'is_synchronized': is_synchronized,
            'where': where_clause,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if hasattr(self, '_extracted_calendar_request_fields'):
            space_id = (
                self._extracted_calendar_request_fields.calendar_request_fields.space_id
            )
        else:
            space_id = self._space.space.space_id

        if not space_id:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text='Space ID is not provided',
                error_meta={
                    'request_fields': self._extracted_calendar_request_fields.calendar_request_fields,
                },
            )
