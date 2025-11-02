"""
backend.apps.order_item.stores.bulk_created_venue_order_items
"""

from typing import Any, Dict

from buildpg import MultipleValues, Values, funcs

from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.models import OrderItemModel
from backend.apps.order_item.stores.protocols import (
    OrderItemsProtocol,
)
from backend.apps.order_item.types import OrderItemStatuses
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkCreatedVenueOrderItems(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedOrderItemFieldsProtocol |
    BookingProtocol |
    OrderProtocol -> ( BulkCreatedOrderByVenueItems ) ->
        OrderItemsProtocol
    """

    SQL_FILE_PATH: str = 'apps/order_item/queries/bulk_created_order_items.sql'

    # Inputs
    _created_booking: BookingProtocol
    _created_order: OrderProtocol
    _db_connected: DBConnectedProtocol
    _extracted_order_item_fields: ExtractedOrderItemFieldsProtocol

    async def output(self) -> OrderItemsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            order_items = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not order_items or len(
                self._extracted_order_item_fields.order_item_fields
            ) != len(order_items):
                raise exceptions.RecordCreatingError(
                    entity=self.__class__.__name__,
                )
            return OrderItemsProtocol(
                order_items=[
                    OrderItemModel(**order_item) for order_item in order_items
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        is_pending_for_discount = funcs.cast(False, 'boolean')
        space_id = funcs.cast(None, 'int')
        values = [
            Values(
                order_id=funcs.cast(self._created_order.order.order_id, 'int'),
                booking_id=funcs.cast(
                    self._created_booking.booking.booking_id, 'int'
                ),
                reference_id=funcs.cast(field_names.reference_id, 'int'),
                order_item_type=funcs.cast(
                    field_names.order_item_type.value,
                    'bookingorderitemtypes',
                ),
                price=funcs.cast(field_names.price, 'float'),
                vat=funcs.cast(field_names.vat, 'int'),
                quantity=funcs.cast(field_names.quantity, 'int'),
                order_item_status=funcs.cast(
                    OrderItemStatuses.PENDING.value,
                    'orderitemstatuses',
                ),
                order_item_description=funcs.cast(
                    field_names.order_item_description, 'text'
                ),
                order_item_name=funcs.cast(
                    field_names.order_item_name, 'text'
                ),
            )
            for field_names in self._extracted_order_item_fields.order_item_fields
        ]
        multiple_values = MultipleValues(*values)

        return {
            'is_pending_for_discount': is_pending_for_discount,
            'space_id': space_id,
            'values': multiple_values,
        }
