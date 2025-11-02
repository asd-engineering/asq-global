"""
backend.apps.order.resources.created_venue_order
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
)
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
from backend.apps.order.models import OrderModel
from backend.apps.order.stores.protocols import OrderProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedVenueOrder(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    BookingProtocol |
    ExtractedBookingFieldsProtocol -> ( CreatedVenueOrder ) -> OrderProtocol
    """

    SQL_FILE_PATH: str = 'apps/order/queries/created_venue_order.sql'

    # Inputs
    _created_booking: BookingProtocol
    _db_connected: DBConnectedProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol

    async def output(self) -> OrderProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            order = await self.run_query('fetchrow_b', **sql_values)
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
        # TODO: Not needed until offers are implemented
        # offer_validity_time = funcs.cast(fields.offer_validity_time, 'int')
        offer_validity_time = funcs.cast(30, 'int')
        # TODO: Not needed until offers are implemented
        # order_cancellation_time = funcs.cast(
        #     fields.order_cancellation_time,
        #     'int',
        # )
        order_cancellation_time = funcs.cast(30, 'int')
        order_dispute_time = funcs.cast(
            settings.ORDER_DISPUTE_DEFAULT_TIME, 'int'
        )
        order_meta = funcs.cast(None, 'jsonb')
        venue_id = funcs.cast(self._created_booking.booking.venue_id, 'int')

        return {
            'booking_id': booking_id,
            'offer_validity_time': offer_validity_time,
            'order_cancellation_time': order_cancellation_time,
            'order_dispute_time': order_dispute_time,
            'order_meta': order_meta,
            'venue_id': venue_id,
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
        #             error_key='customer_details.not_filled',
        #             entity='booking',
        #             error_text='Customer info section was not filled',
        #         )
