"""
backend.apps.booking_account.stores.created_booking_account
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.booking_account.types import BookingAccountRelationTypes
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedBookingAccount(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    BookingProtocol -> (
        CreatedBookingAccount
    ) -> BookingAccountProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/booking_account/queries/create_booking_account.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _created_booking: BookingProtocol

    async def output(self) -> BookingAccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account = self._request.get('account')
        sql_values = self._prepare_sql_values()

        try:
            booking_account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': account.account_id,
                    'booking_id': self._created_booking.booking.booking_id,
                    'relation_type': BookingAccountRelationTypes.BOOKER.value,
                },
            ) from exc
        else:
            return BookingAccountProtocol(
                booker=AccountModel(**booking_account)
                if booking_account
                else None,
                payer=None,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account = self._request.get('account')
        account_id = funcs.cast(account.account_id, 'int')
        booking_id = funcs.cast(
            self._created_booking.booking.booking_id, 'int'
        )
        relation_type = funcs.cast(
            BookingAccountRelationTypes.BOOKER.value,
            'bookingaccountrelationtypes',
        )

        return {
            'account_id': account_id,
            'booking_id': booking_id,
            'relation_type': relation_type,
        }
