"""
backend.apps.booking.stores.created_venue_booking
"""

from typing import Any, Dict

from asyncpg import NoDataFoundError
from buildpg import Values, funcs
from buildpg.asyncpg import ForeignKeyViolationError

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.validators.protocols import (
    ValidVenueWorkingTimeProtocol,
    ValidBookingSlotsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.role.role_type import RoleType
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedVenueBooking(Flowable, SQLReadingMixin):
    """
    BookingProtocol |
    ExtractedVenueIdProtocol |
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedBookingEditModeProtocol |
    ValidVenueWorkingTimeProtocol |
    ValidBookingSlotsProtocol  -> (
        CreatedVenueBooking
    ) -> BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/created_venue_booking.sql'

    # Inputs
    _cancelled_booking: BookingProtocol
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol
    _valid_booking_slots: ValidBookingSlotsProtocol
    _valid_venue_working_time: ValidVenueWorkingTimeProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return (
            super().is_active()
            and self._valid_venue_working_time.is_valid
            and self._valid_booking_slots.is_valid
            and self._cancelled_booking
        )

    async def output(self) -> BookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            booking = await self.run_query('fetchrow_b', **sql_values)
        except (NoDataFoundError, ForeignKeyViolationError) as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'venue_id': self._extracted_venue_id.venue_id},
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
            return BookingProtocol(
                booking=BookingModel(**booking) if booking else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        fields_data = {
            'venue_id': funcs.cast(self._extracted_venue_id.venue_id, 'int'),
            'booking_start': funcs.cast(
                self._extracted_booking_fields.booking_fields.booking_start,
                'timestamp',
            ),
            'booking_end': funcs.cast(
                self._extracted_booking_fields.booking_fields.booking_end,
                'timestamp',
            ),
            # TODO: Deprecate this field
            # 'attendees': funcs.cast(self._extracted_booking_fields.booking_fields.attendees, 'int'),
            'attendees': funcs.cast(1, 'int'),
            # TODO: Not needed until offers are implemented
            # 'order_cancellation_time': funcs.cast(
            #     self._extracted_booking_fields.booking_fields.order_cancellation_time, 'int'
            # ),
            'order_cancellation_time': funcs.cast(30, 'int'),
            # TODO: Not needed until offers are implemented
            # if booking is offer then offer validity time overrules default reservation time
            # 'offer_validity_time': funcs.cast(
            #     self._extracted_booking_fields.booking_fields.offer_validity_time
            #     or settings.RESERVATION_DEFAULT_TIME,
            #     'int',
            # ),
            'offer_validity_time': funcs.cast(
                settings.RESERVATION_DEFAULT_TIME, 'int'
            ),
        }
        values = Values(**fields_data)
        origin_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'origin_id': origin_id,
            'timezone': timezone,
            'values': values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        host = self._request.get('account')
        if host.role_type not in (
            RoleType.OWNER.value,
            RoleType.VENUE_MANAGER.value,
        ):
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='Only hosts can create a venue offer',
                error_meta={'account': host.model_dump()},
            )
