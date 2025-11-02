"""
backend.apps.booking.stores.created_space_booking
"""

from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
    BookingCalculationProtocol,
    BookingTypeProtocol,
)
from backend.apps.booking.validators.protocols import (
    ValidBookingLimitProtocol,
    ValidBookBeforeRulesProtocol,
    ValidVenueWorkingTimeProtocol,
    ValidBookingSlotsProtocol,
    ValidInventoryLimitsProtocol,
    ValidSpaceActivityProtocol,
    ValidAttendeesProtocol,
    ValidMandatoryServicesProtocol,
)
from backend.apps.calendar.stores.protocols import CalendarEventsProtocol
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedSpaceBooking(Flowable, SQLReadingMixin):
    """
    BookingCalculationProtocol |
    BookingProtocol |
    BookingTypeProtocol |
    DBConnectedProtocol |
    CalendarEventsProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedSpaceIdProtocol |
    ValidAttendeesProtocol |
    ValidBookBeforeRulesProtocol |
    ValidBookingLimitProtocol |
    ValidBookingSlotsProtocol |
    ValidInventoryLimitsProtocol |
    ValidSpaceActivityProtocol |
    ValidVenueWorkingTimeProtocol |
    ValidMandatoryServicesProtocol |
    CouponProtocol -> (
        CreatedSpaceBooking
    ) -> BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/created_space_booking.sql'

    # Inputs
    _booking_calculation: BookingCalculationProtocol
    _booking_type: BookingTypeProtocol
    _cancelled_booking: BookingProtocol  # can be None
    _coupon: CouponProtocol  # can be None
    _db_connected: DBConnectedProtocol
    _deleted_calendar_events: CalendarEventsProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _valid_attendees: ValidAttendeesProtocol
    _valid_book_before_rules: ValidBookBeforeRulesProtocol
    _valid_booking_limit: ValidBookingLimitProtocol
    _valid_booking_slots: ValidBookingSlotsProtocol
    _valid_inventory_limits: ValidInventoryLimitsProtocol
    _valid_mandatory_services: ValidMandatoryServicesProtocol
    _valid_space_activity: ValidSpaceActivityProtocol
    _valid_venue_working_time: ValidVenueWorkingTimeProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return (
            super().is_active()
            and self._valid_venue_working_time.is_valid
            and self._valid_booking_slots.is_valid
            and self._valid_book_before_rules.is_allowed
            and self._valid_booking_limit.is_valid
            and self._valid_inventory_limits.is_valid
            and self._valid_attendees.is_valid
            and self._valid_space_activity.is_allowed
            and self._valid_mandatory_services.is_valid
            and self._cancelled_booking
            and self._deleted_calendar_events
        )

    async def output(self) -> BookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            booking = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            request_fields = (
                self._extracted_booking_fields.booking_fields.model_dump()
            )
            request_fields[
                'booking_start'
            ] = f"{request_fields['booking_start']:%d %b %Y, %H:%M}"
            request_fields[
                'booking_end'
            ] = f"{request_fields['booking_end']:%d %b %Y, %H:%M}"

            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'fields': request_fields},
            ) from exc
        else:
            if booking is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'space_id': self._extracted_space_id.space_id},
                )
            return BookingProtocol(booking=BookingModel(**booking))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        fields_data = {
            'space_id': funcs.cast(self._extracted_space_id.space_id, 'int'),
            'booking_start': funcs.cast(
                self._extracted_booking_fields.booking_fields.booking_start,
                'timestamp',
            ),
            'booking_end': funcs.cast(
                self._extracted_booking_fields.booking_fields.booking_end,
                'timestamp',
            ),
            # TODO: Not needed until offers are implemented
            # 'preparation_time': funcs.cast(self._extracted_booking_fields.booking_fields.preparation_time, 'int'),
            'preparation_time': funcs.cast(None, 'int'),
            # TODO: Not needed until offers are implemented
            # 'cleaning_time': funcs.cast(self._extracted_booking_fields.booking_fields.cleaning_time, 'int'),
            'cleaning_time': funcs.cast(None, 'int'),
            # TODO: Not needed until offers are implemented
            # 'order_cancellation_time': funcs.cast(
            #     self._extracted_booking_fields.booking_fields.order_cancellation_time, 'int'
            # ),
            'order_cancellation_time': funcs.cast(None, 'int'),
            # TODO: Not needed until offers are implemented
            # if booking is offer then offer validity time overrules default reservation time
            # 'offer_validity_time': funcs.cast(
            #     self._extracted_booking_fields.booking_fields.offer_validity_time
            #     or settings.RESERVATION_DEFAULT_TIME,
            #     'int',
            # )
            'offer_validity_time': funcs.cast(
                settings.RESERVATION_DEFAULT_TIME, 'int'
            ),
            'attendees_number': funcs.cast(
                self._extracted_booking_fields.booking_fields.attendees, 'int'
            ),
            'booking_type': funcs.cast(
                self._booking_type.booking_type.value, 'bookingtypes'
            ),
        }
        values = Values(**fields_data)
        # TODO: Not needed until offers are implemented
        # is_offer = funcs.cast(self._extracted_booking_fields.booking_fields.is_offer, 'boolean')
        is_offer = funcs.cast(
            False, 'boolean'
        )  # TODO: Not needed until offers are implemented
        is_pending_for_discount = funcs.cast(
            self._extracted_booking_fields.booking_fields.is_pending_for_discount,
            'boolean',
        )
        coupon_id = funcs.cast(
            self._coupon.coupon.coupon_id if self._coupon.coupon else None,
            'int',
        )
        origin_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'coupon_id': coupon_id,
            'is_offer': is_offer,
            'is_pending_for_discount': is_pending_for_discount,
            'origin_id': origin_id,
            'timezone': timezone,
            'values': values,
        }
