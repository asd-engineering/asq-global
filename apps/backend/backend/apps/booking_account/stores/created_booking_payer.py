"""
backend.apps.booking_account.stores.created_booking_payer
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.booking_account.extractors.protocols import (
    ExtractedBookingPayerDetailsProtocol,
)
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedBookingPayer(SQLReadingMixin, Flowable):
    """
    DBConnectedProtocol |
    ExtractedBookingPayerDetailsProtocol -> (
        CreatedBookingPayer
    ) -> BookingAccountProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/booking_account/queries/create_booking_payer.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _payer_details: ExtractedBookingPayerDetailsProtocol

    async def output(self) -> BookingAccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            payer_account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'email': self._payer_details.payer_details.email},
            ) from exc
        else:
            return BookingAccountProtocol(
                payer=AccountModel(**payer_account) if payer_account else None,
                booker=None,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        email = funcs.cast(self._payer_details.payer_details.email, 'varchar')
        first_name = funcs.cast(
            self._payer_details.payer_details.full_name.split(' ')[0],
            'varchar',
        )
        last_name = funcs.cast(
            self._payer_details.payer_details.full_name.split(' ')[-1],
            'varchar',
        )
        phone_number = funcs.cast(
            self._payer_details.payer_details.phone_number, 'varchar'
        )
        organisation = funcs.cast(
            self._payer_details.payer_details.organisation, 'varchar'
        )
        address = funcs.cast(
            self._payer_details.payer_details.address, 'varchar'
        )
        booking_id = funcs.cast(
            self._payer_details.payer_details.booking_id, 'int'
        )

        return {
            'address': address,
            'booking_id': booking_id,
            'email': email,
            'first_name': first_name,
            'last_name': last_name,
            'organisation': organisation,
            'phone_number': phone_number,
        }
