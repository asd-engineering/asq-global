"""
backend.apps.booking.validators.refund_preparation
"""
from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.booking.validators.models import RefundInputModel
from backend.apps.booking.validators.protocols import (
    AllowedRefundingProtocol,
    RefundPreparationProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class RefundPreparation(Flowable):
    """
    AllowedRefundingProtocol |
    OrderProtocol |
    OrderItemsProtocol -> (
        RefundPreparation
    ) -> RefundPreparationProtocol
    """

    # Inputs
    _allowed_refunding: AllowedRefundingProtocol
    _specific_order: OrderProtocol
    _all_order_items: OrderItemsProtocol

    async def output(self) -> RefundPreparationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        is_refund_allowed = self._allowed_refunding.is_refunding_allowed
        if not is_refund_allowed:
            return RefundPreparationProtocol(
                is_refunding_allowed=False, refund_body=None, payment_id=None
            )

        order = self._specific_order.order

        refund_value = order.total_paid
        refund_body = {
            'amount': {'currency': 'EUR', 'value': ("%.2f" % refund_value)},
            'metadata': {'order_id': order.order_id},
        }
        order_items = self._all_order_items.order_items
        payment_id = order_items[0].payment_id

        return RefundPreparationProtocol(
            is_refunding_allowed=True,
            payment_id=payment_id,
            refund_body=RefundInputModel(**refund_body),
        )


class ChangeRequestRefundPreparation(Flowable, SQLReadingMixin):
    """
    BookingProtocol |
    DBConnectedProtocol -> (
        ChangeRequestRefundPreparation
    ) -> RefundPreparationProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/refunded_change_request.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _booking: BookingProtocol

    async def output(self) -> RefundPreparationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._booking.booking:
            return RefundPreparationProtocol(
                is_refunding_allowed=False, refund_body=None, payment_id=None
            )

        sql_values = self._prepare_sql_values()

        try:
            refund_details = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if refund_details is None:
                return RefundPreparationProtocol(
                    is_refunding_allowed=False,
                    refund_body=None,
                    payment_id=None,
                )

            booking_status = refund_details['booking_status']
            has_cancellation_dl_passed = refund_details[
                'has_cancellation_dl_passed'
            ]
            has_event_started = refund_details['has_event_started']
            is_booking_free = refund_details['is_booking_free']
            is_new_booking_cheaper = refund_details['is_new_booking_cheaper']
            price_difference = refund_details['price_difference']

            if any(
                [
                    booking_status != BookingStatusTypes.PAID.value,
                    has_cancellation_dl_passed,
                    has_event_started,
                    is_booking_free,
                    not is_new_booking_cheaper,
                    price_difference <= 0,
                ]
            ):
                return RefundPreparationProtocol(
                    is_refunding_allowed=False,
                    refund_body=None,
                    payment_id=None,
                )

            refund_order_id = refund_details['order_id']
            refund_value = price_difference
            refund_body = {
                'amount': {
                    'currency': 'EUR',
                    'value': ("%.2f" % refund_value),
                },
                'metadata': {'order_id': refund_order_id},
            }
            payment_id = refund_details['payment_id']

            return RefundPreparationProtocol(
                is_refunding_allowed=True,
                payment_id=payment_id,
                refund_body=RefundInputModel(**refund_body),
                is_change_request=True,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(self._booking.booking.booking_id, 'int')

        return {
            'booking_id': booking_id,
        }
