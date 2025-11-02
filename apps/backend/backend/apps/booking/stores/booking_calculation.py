"""
backend.apps.booking.stores.booking_calculation
"""

from typing import Any, Dict

from buildpg import funcs, Values

from backend.apps.account.models import AccountModel
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
    ExtractedCalculationDetailsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.mixins.booking_calculation import (
    BookingCalculationMixin,
)
from backend.apps.booking.models import BookingCalculationModel
from backend.apps.booking.stores.protocols import BookingCalculationProtocol
from backend.apps.coupon.extractors.protocols import ExtractedCouponIdProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.types import OrderItemTypes
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class BookingCalculation(Flowable, SQLReadingMixin, BookingCalculationMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedOrderItemFieldsProtocol |
    ExtractedCouponIdProtocol -> (
        BookingCalculation
    ) -> BookingCalculationProtocol

    Component executes calculations of the booking set-up given the user selections, such as:
    - space
    - date and time of the event
    - desired seating configuration
    - list of services on demand
    - possible discount request
    - possible discount coupon effect
    - applied coupons (if any)
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/booking_calculation.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_coupon_id: ExtractedCouponIdProtocol
    _extracted_order_item_fields: ExtractedOrderItemFieldsProtocol

    async def output(self) -> BookingCalculationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            booking_duration = self.get_booking_duration_in_hours(
                self._extracted_booking_fields.booking_fields.booking_start,
                self._extracted_booking_fields.booking_fields.booking_end,
            )
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'booking_fields': self._extracted_booking_fields.booking_fields.model_dump()
                    if self._extracted_booking_fields.booking_fields
                    else None,
                },
            ) from exc

        sql_values = self._prepare_sql_values(booking_duration)

        try:
            result = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not result or not result.get('calculation_details'):
                raise exceptions.ProcessingError(
                    entity=self.__class__.__name__,
                    error_text='Calculation details could not be fetched',
                    error_type=exceptions.ErrorTypes.SYSTEM,
                )

            calculations = self.make_calculations(
                calculations=result['calculation_details'],
                input_order_items=self._extracted_order_item_fields.order_item_fields,
                is_discount_requested=self._extracted_booking_fields.booking_fields.is_pending_for_discount,
                booking_duration=booking_duration,
                is_preliminary=False,
            )
            calculations['reservations_limit'] = settings.RESERVATIONS_LIMIT

            return BookingCalculationProtocol(
                booking_calculation=BookingCalculationModel(**calculations)
            )

    def _prepare_sql_values(self, booking_duration: float) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id, configuration_id, _service_ids = None, None, []
        for item in self._extracted_order_item_fields.order_item_fields:
            if item.order_item_type == OrderItemTypes.SPACE:
                space_id = item.reference_id
            elif item.order_item_type == OrderItemTypes.CONFIGURATION:
                configuration_id = item.reference_id
            elif item.order_item_type == OrderItemTypes.SERVICE:
                _service_ids.append(item.reference_id)
        account: AccountModel = self._request.get('account')

        space_id = funcs.cast(space_id, 'int')
        configuration_id = funcs.cast(configuration_id, 'int')
        service_ids = Values(*_service_ids) if _service_ids else Values(0)
        booking_duration = funcs.cast(booking_duration, 'float')
        has_services = funcs.cast(bool(_service_ids), 'boolean')
        account_id = funcs.cast(account.account_id if account else None, 'int')
        coupon_id = funcs.cast(self._extracted_coupon_id.coupon_id, 'int')
        reservation_limit = funcs.cast(settings.RESERVATIONS_LIMIT, 'int')

        return {
            'account_id': account_id,
            'booking_duration': booking_duration,
            'configuration_id': configuration_id,
            'coupon_id': coupon_id,
            'has_services': has_services,
            'is_booking_edit_mode': bool(
                self._extracted_booking_edit_mode.booking_edit_mode
                and self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            ),
            'reservation_limit': reservation_limit,
            'service_ids': service_ids,
            'space_id': space_id,
        }


class PreliminaryBookingCalculation(
    Flowable, SQLReadingMixin, BookingCalculationMixin
):
    """
    DBConnectedProtocol |
    ExtractedCalculationDetailsProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedCouponIdProtocol -> (
        PreliminaryBookingCalculation
    ) -> BookingCalculationProtocol

    Component executes preliminary calculation of the booking set-up given the user selections, such as:
    - space
    - date and time of the event
    - desired seating configuration
    - list of services on demand
    - possible discount request
    - possible discount coupon effect
    - applied coupons (if any)
    - if the user has reached the reservations limit
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/booking_calculation.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_calculation_details: ExtractedCalculationDetailsProtocol
    _extracted_coupon_id: ExtractedCouponIdProtocol

    async def output(self) -> BookingCalculationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            booking_duration = self.get_booking_duration_in_hours(
                self._extracted_calculation_details.preliminary_calculation_details.booking_start,
                self._extracted_calculation_details.preliminary_calculation_details.booking_end,
            )
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        sql_values = self._prepare_sql_values(booking_duration)

        try:
            result = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            calculations = self.make_calculations(
                calculations=result['calculation_details'],
                input_order_items=self._extracted_calculation_details.preliminary_calculation_details.order_items,
                is_discount_requested=(
                    self._extracted_calculation_details.preliminary_calculation_details.is_discount_requested
                ),
                booking_duration=booking_duration,
                is_preliminary=True,
            )
            calculations['reservations_limit'] = settings.RESERVATIONS_LIMIT

            return BookingCalculationProtocol(
                booking_calculation=BookingCalculationModel(**calculations)
            )

    def _prepare_sql_values(self, booking_duration: float) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id, configuration_id, _service_ids = None, None, []
        for (
            item
        ) in (
            self._extracted_calculation_details.preliminary_calculation_details.order_items
        ):
            if item.order_item_type == OrderItemTypes.SPACE:
                space_id = item.reference_id
            elif item.order_item_type == OrderItemTypes.CONFIGURATION:
                configuration_id = item.reference_id
            elif item.order_item_type == OrderItemTypes.SERVICE:
                _service_ids.append(item.reference_id)
        account: AccountModel = self._request.get('account')

        space_id = funcs.cast(space_id, 'int')
        configuration_id = funcs.cast(configuration_id, 'int')
        service_ids = Values(*_service_ids) if _service_ids else Values(0)
        booking_duration = funcs.cast(booking_duration, 'float')
        has_services = funcs.cast(bool(_service_ids), 'boolean')
        account_id = funcs.cast(account.account_id if account else None, 'int')
        coupon_id = funcs.cast(self._extracted_coupon_id.coupon_id, 'int')
        reservation_limit = funcs.cast(settings.RESERVATIONS_LIMIT, 'int')

        return {
            'account_id': account_id,
            'booking_duration': booking_duration,
            'configuration_id': configuration_id,
            'coupon_id': coupon_id,
            'has_services': has_services,
            'is_booking_edit_mode': bool(
                self._extracted_booking_edit_mode.booking_edit_mode
                and self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            ),
            'reservation_limit': reservation_limit,
            'service_ids': service_ids,
            'space_id': space_id,
        }
