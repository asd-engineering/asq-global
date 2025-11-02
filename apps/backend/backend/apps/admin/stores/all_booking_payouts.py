"""
backend.apps.admin.stores.all_booking_payouts
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.admin.models import BookingPayoutModel
from backend.apps.admin.stores.protocols import BookingPayoutsProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class AllBookingPayouts(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        AllBookingPayouts
    ) -> BookingPayoutsProtocol
    """

    SQL_FILE_PATH: str = 'apps/admin/queries/all_booking_payouts.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> BookingPayoutsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            bookings = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return BookingPayoutsProtocol(
                bookings=[
                    BookingPayoutModel(**booking) for booking in bookings
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'timezone': timezone,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        is_admin = account.is_admin

        if not is_admin:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='Only admins can get the list of booking payouts',
                error_meta={'account': account.model_dump()},
            )
