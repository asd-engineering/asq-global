"""
backend.apps.booking_account.stores.specific_booking_account
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.account.models import AccountModel
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.booking_account.types import BookingAccountRelationTypes
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order.extractors.protocols import ExtractedOrderIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _SpecificBookingAccount(Flowable, SQLReadingMixin):
    """
    ... |
    DBConnectedProtocol -> ( _SpecificBookingAccount ) -> BookingAccountProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/booking_account/queries/specific_booking_account.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> BookingAccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        booker, payer = None, None
        sql_values = self._prepare_sql_values()
        entity_name = sql_values.pop('entity_name')

        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if entity_name == 'payer':
                payer = AccountModel(**account) if account else None
            elif entity_name == 'booker':
                booker = AccountModel(**account) if account else None

            return BookingAccountProtocol(booker=booker, payer=payer)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class PayerAccountByOrderId(_SpecificBookingAccount):
    """
    ExtractedOrderIdProtocol |
    DBConnectedProtocol -> ( PayerAccountByOrderId ) -> BookingAccountProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_order_id: ExtractedOrderIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = funcs.AND(
            V('o.order_id')
            == funcs.cast(self._extracted_order_id.order_id, 'int'),
            V('rba.relation_type')
            == funcs.cast(
                BookingAccountRelationTypes.PAYER.value,
                'bookingaccountrelationtypes',
            ),
        )

        return {
            'entity_name': 'payer',
            'where': where_clause,
        }
