"""
backend.apps.booking.stores.all_bookings
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingOverviewFilterProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingsProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class AllUserBookings(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingOverviewFilterProtocol -> (
        AllUserBookings
    ) -> BookingsProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/all_guest_bookings.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_overview_filters: ExtractedBookingOverviewFilterProtocol

    async def output(self) -> BookingsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()
        error_payload = sql_values.pop('error_payload')

        try:
            bookings = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={error_payload['key']: error_payload['value']},
            ) from exc
        else:
            return BookingsProtocol(
                bookings=[BookingModel(**booking) for booking in bookings]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        if account.account_state == UserRoleStates.VENDOR:
            self.SQL_FILE_PATH = 'apps/booking/queries/all_vendor_bookings.sql'

        account_id = funcs.cast(account.account_id, 'int')
        date_start = funcs.cast(
            self._extracted_overview_filters.date_start, 'varchar'
        )
        date_end = funcs.cast(
            self._extracted_overview_filters.date_end, 'varchar'
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'error_payload': {
                'key': 'account_id',
                'value': account.account_id,
            },
            'account_id': account_id,
            'date_start': date_start,
            'date_end': date_end,
            'timezone': timezone,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._request.get('account'):
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='Account is not found in request',
            )
