"""
backend.apps.booking.extractors.protocols
"""
from datetime import datetime
from typing import Optional

from pydantic import field_validator, PositiveInt, Field
from pydantic.dataclasses import dataclass
from pydantic_core.core_schema import FieldValidationInfo

from backend.apps.base.validators.annotated_validators import (
    SanitizedStr,
    str_to_datetime,
)
from backend.apps.booking.validators.models import (
    BookingUpdateModel,
    BookingMeetingModel,
    BookingInputModel,
    PreliminaryBookingCalculationsInputModel,
    BookingEditModeModel,
)


@dataclass
class ExtractedBookingIdProtocol:
    """
    Step-component output type
    """

    booking_id: Optional[PositiveInt]


@dataclass
class ExtractedBookingHashProtocol:
    """
    Step-component output type
    """

    booking_hash: Optional[str] = Field(min_length=6, max_length=8)


@dataclass
class ExtractedBookingFieldsProtocol:
    """
    Step-component output type
    """

    booking_fields: BookingInputModel


@dataclass
class ExtractedBookingUpdateFieldsProtocol:
    """
    Step-component output type
    """

    booking_fields: BookingUpdateModel


@dataclass
class ExtractedBookingMeetingFieldsProtocol:
    """
    Step-component output type
    """

    booking_meeting_fields: BookingMeetingModel


@dataclass
class ExtractedBookingCancellationFieldsProtocol:
    """
    Step-component output type
    """

    reason: SanitizedStr
    opted_out_as_prospect: Optional[bool] = False
    only_updates: Optional[bool] = False


@dataclass
class ExtractedBookingTimeslotsProtocol:
    """
    Step-component output type
    """

    booking_start: str
    booking_end: str

    @field_validator('booking_start', 'booking_end')
    def validate_slots(
        cls, v: str, info: FieldValidationInfo  # noqa: B902
    ) -> datetime:
        """
        Booking end must be always greater than booking start
        """

        as_date = str_to_datetime(v)

        if (
            v
            and 'booking_start' in info.data
            and as_date < info.data['booking_start']
        ):
            raise ValueError(
                'Booking end datetime must be greater than booking start'
            )

        return as_date


@dataclass
class ExtractedCalculationDetailsProtocol:
    """
    Step-component output type
    """

    preliminary_calculation_details: PreliminaryBookingCalculationsInputModel


@dataclass
class ExtractedBookingEditModeProtocol:
    """
    Step-component output type
    """

    booking_edit_mode: Optional[BookingEditModeModel]


@dataclass
class ExtractedBookingOverviewFilterProtocol:
    """
    Step-component output type
    """

    date_start: Optional[str] = None
    date_end: Optional[str] = None

    @field_validator('date_start', 'date_end')
    def validate_slots(
        cls, v: Optional[str], info: FieldValidationInfo  # noqa: B902
    ) -> Optional[str]:
        """
        Date end must be always greater than date start
        """

        if not v:
            if info.data.get('date_start'):
                raise ValueError(
                    'End date is required if start date is provided'
                )
            return v

        as_date = str_to_datetime(v)

        if (
            v
            and 'date_start' in info.data
            and as_date < str_to_datetime(info.data['date_start'])
        ):
            raise ValueError('End date must be greater than start date')

        return v
