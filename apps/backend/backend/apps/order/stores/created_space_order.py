"""
backend.apps.order.resources.created_space_order
"""

from typing import Any, Dict

from asyncpg import NoDataFoundError
from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
    BookingCalculationProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order.models import OrderModel
from backend.apps.order.stores.protocols import OrderProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedSpaceOrder(Flowable, SQLReadingMixin):
    """
    BookingCalculationProtocol |
    BookingProtocol |
    DBConnectedProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedBookingFieldsProtocol -> ( CreatedSpaceOrder ) -> OrderProtocol
    """

    SQL_FILE_PATH: str = 'apps/order/queries/created_space_order.sql'

    # Inputs
    _booking_calculation: BookingCalculationProtocol
    _created_booking: BookingProtocol
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol

    async def output(self) -> OrderProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            order = await self.run_query('fetchrow_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={
                    'space_id': self._created_booking.booking.space_id
                },
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._extracted_booking_fields.booking_fields
                },
            ) from exc
        else:
            return OrderProtocol(order=OrderModel(**order))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(
            self._created_booking.booking.booking_id, 'int'
        )
        discount_total = funcs.cast(
            self._booking_calculation.booking_calculation.discount, 'float4'
        )
        # TODO: Not needed until offers are implemented
        # offer_validity_time = funcs.cast(fields.offer_validity_time, 'int')
        offer_validity_time = funcs.cast(None, 'int')
        # TODO: Not needed until offers are implemented
        # order_cancellation_time = funcs.cast(
        #     fields.order_cancellation_time, 'int'
        # )
        order_cancellation_time = funcs.cast(None, 'int')
        order_dispute_time = funcs.cast(
            settings.ORDER_DISPUTE_DEFAULT_TIME, 'int'
        )
        order_meta = funcs.cast(None, 'jsonb')
        order_subtotal = funcs.cast(
            self._booking_calculation.booking_calculation.subtotal, 'float'
        )
        order_total = funcs.cast(
            self._booking_calculation.booking_calculation.total_vat_incl,
            'float4',
        )
        order_total_vat_excl = funcs.cast(
            self._booking_calculation.booking_calculation.total_vat_excl,
            'float4',
        )
        origin_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        payout_total = funcs.cast(
            self._booking_calculation.booking_calculation.payout_total, 'float'
        )
        service_fee = funcs.cast(
            self._booking_calculation.booking_calculation.service_fee_total,
            'float4',
        )
        service_fee_total = funcs.cast(
            self._booking_calculation.booking_calculation.service_fee_total_vat_incl,
            'float4',
        )
        service_fee_vat = funcs.cast(
            self._booking_calculation.booking_calculation.service_fee_vat,
            'float4',
        )
        space_id = funcs.cast(self._created_booking.booking.space_id, 'int')
        vat_total = funcs.cast(
            self._booking_calculation.booking_calculation.total_vat, 'float4'
        )

        return {
            'booking_id': booking_id,
            'discount_total': discount_total,
            'offer_validity_time': offer_validity_time,
            'order_cancellation_time': order_cancellation_time,
            'order_dispute_time': order_dispute_time,
            'order_meta': order_meta,
            'order_subtotal': order_subtotal,
            'order_total': order_total,
            'order_total_vat_excl': order_total_vat_excl,
            'origin_id': origin_id,
            'payout_total': payout_total,
            'service_fee': service_fee,
            'service_fee_total': service_fee_total,
            'service_fee_vat': service_fee_vat,
            'space_id': space_id,
            'vat_total': vat_total,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        # is_offer = fields.is_offer  # TODO: Not needed until offers are implemented

        # TODO: Not needed until offers are implemented
        # if is_offer:
        #     order_meta = fields.customer.model_dump() if fields.customer else {}
        #     if not order_meta:
        #         raise exceptions.JsonBadRequest(
        #             entity=self.__class__.__name__,
        #             error_key='customer_details.not_filled',
        #             error_text='Customer info section was not filled',
        #         )
