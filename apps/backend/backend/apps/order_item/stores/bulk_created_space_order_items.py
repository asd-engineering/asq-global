"""
backend.apps.order_item.stores.bulk_created_space_order_items
"""

from typing import Any, Dict

from buildpg import MultipleValues, Values, funcs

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
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.models import OrderItemModel
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.apps.order_item.types import OrderItemTypes
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkCreatedSpaceOrderItems(Flowable, SQLReadingMixin):
    """
    BookingCalculationProtocol |
    BookingProtocol |
    OrderProtocol |
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedOrderItemFieldsProtocol |
    ExtractedBookingEditModeProtocol -> ( BulkCreatedOrderBySpaceItems ) ->
        OrderItemsProtocol
    """

    SQL_FILE_PATH: str = 'apps/order_item/queries/bulk_created_order_items.sql'

    # Inputs
    _booking_calculation: BookingCalculationProtocol
    _created_booking: BookingProtocol
    _created_order: OrderProtocol
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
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
                    error_text='Some of the order items failed to be created',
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

        booking_id = funcs.cast(
            self._created_booking.booking.booking_id, 'int'
        )
        order_id = funcs.cast(self._created_order.order.order_id, 'int')
        origin_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        service_fee_rate = funcs.cast(
            self._booking_calculation.booking_calculation.service_fee_rate,
            'int',
        )
        configuration_id = None
        for item in self._extracted_order_item_fields.order_item_fields:
            if item.order_item_type == OrderItemTypes.CONFIGURATION:
                configuration_id = item.reference_id
        values = [
            # space item
            Values(
                reference_id=funcs.cast(
                    self._created_booking.booking.space_id, 'int'
                ),
                order_item_type=funcs.cast(
                    OrderItemTypes.SPACE.value, 'bookingorderitemtypes'
                ),
                price=funcs.cast(
                    self._booking_calculation.booking_calculation.space_price_with_discount,
                    'float4',
                ),
                order_item_total=funcs.cast(
                    self._booking_calculation.booking_calculation.space_price,
                    'float4',
                ),
                vat=funcs.cast(
                    self._booking_calculation.booking_calculation.space_vat_total,
                    'float4',
                ),
                vat_rate=funcs.cast(
                    self._booking_calculation.booking_calculation.vat_rate,
                    'int',
                ),
                quantity=funcs.cast(1, 'int'),
                order_item_status=funcs.cast(
                    self._created_booking.booking.booking_status,
                    'orderitemstatuses',
                ),
                order_item_description=funcs.cast(
                    None, 'text'
                ),  # TODO: Offers
                order_item_name=funcs.cast(None, 'text'),  # TODO: Offers
                discount_rate=funcs.cast(
                    self._booking_calculation.booking_calculation.discount_rate,
                    'int',
                ),
                is_pending_for_discount=funcs.cast(
                    self._extracted_booking_fields.booking_fields.is_pending_for_discount,
                    'boolean',
                ),
                discount=funcs.cast(
                    self._booking_calculation.booking_calculation.space_price_discount,
                    'float4',
                ),
                service_fee=funcs.cast(
                    self._booking_calculation.booking_calculation.space_price_with_discount_service_fee,
                    'float4',
                ),
            ),
            # configuration item
            Values(
                reference_id=funcs.cast(configuration_id, 'int'),
                order_item_type=funcs.cast(
                    OrderItemTypes.CONFIGURATION.value, 'bookingorderitemtypes'
                ),
                price=funcs.cast(
                    self._booking_calculation.booking_calculation.configuration_price_with_discount,
                    'float4',
                ),
                order_item_total=funcs.cast(
                    self._booking_calculation.booking_calculation.configuration_price,
                    'float4',
                ),
                vat=funcs.cast(
                    self._booking_calculation.booking_calculation.configuration_vat_total,
                    'float4',
                ),
                vat_rate=funcs.cast(
                    self._booking_calculation.booking_calculation.vat_rate,
                    'int',
                ),
                quantity=funcs.cast(1, 'int'),
                order_item_status=funcs.cast(
                    self._created_booking.booking.booking_status,
                    'orderitemstatuses',
                ),
                order_item_description=funcs.cast(
                    None, 'text'
                ),  # TODO: Offers
                order_item_name=funcs.cast(None, 'text'),  # TODO: Offers
                discount_rate=funcs.cast(
                    self._booking_calculation.booking_calculation.discount_rate,
                    'int',
                ),
                is_pending_for_discount=funcs.cast(
                    self._extracted_booking_fields.booking_fields.is_pending_for_discount,
                    'boolean',
                ),
                discount=funcs.cast(
                    self._booking_calculation.booking_calculation.configuration_price_discount,
                    'float4',
                ),
                service_fee=funcs.cast(
                    self._booking_calculation.booking_calculation.configuration_price_with_discount_service_fee,
                    'float4',
                ),
            ),
        ]
        # service items
        values.extend(
            Values(
                reference_id=funcs.cast(item.reference_id, 'int'),
                order_item_type=funcs.cast(
                    OrderItemTypes.SERVICE.value, 'bookingorderitemtypes'
                ),
                price=funcs.cast(
                    item.order_item_price_service_fee_excluded, 'float4'
                ),
                order_item_total=funcs.cast(item.order_item_total, 'float4'),
                vat=funcs.cast(item.vat_total, 'float4'),
                vat_rate=funcs.cast(item.vat_rate, 'int'),
                quantity=funcs.cast(item.quantity, 'int'),
                order_item_status=funcs.cast(
                    self._created_booking.booking.booking_status,
                    'orderitemstatuses',
                ),
                order_item_description=funcs.cast(None, 'text'),
                order_item_name=funcs.cast(None, 'text'),
                discount_rate=funcs.cast(None, 'int'),
                is_pending_for_discount=funcs.cast(False, 'bool'),
                discount=funcs.cast(0, 'float4'),
                service_fee=funcs.cast(item.service_fee, 'float4'),
            )
            for item in self._booking_calculation.booking_calculation.order_items
        )  # TODO: Offers, no discounts for service items are allowed
        multiple_values = MultipleValues(*values)

        return {
            'booking_id': booking_id,
            'order_id': order_id,
            'origin_id': origin_id,
            'service_fee_rate': service_fee_rate,
            'values': multiple_values,
        }
