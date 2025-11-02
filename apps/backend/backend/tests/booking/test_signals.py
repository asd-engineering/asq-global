"""
backend.tests.booking.test_signals
"""

import pytest
from datetime import datetime, timedelta

from backend.apps.base.protocols import GraphOutroProtocol, OutroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking.models import (
    BookingModel,
)
from backend.apps.booking.signals.booking_id_read import BookingIdRead
from backend.apps.booking.signals.listed import Listed
from backend.apps.booking.signals.read import Read
from backend.apps.booking.signals.refund_checked import RefundChecked
from backend.apps.booking.signals.space_booking_created import (
    SpaceBookingCreated,
)
from backend.apps.booking.signals.updated import Updated
from backend.apps.booking.signals.venue_booking_created import (
    VenueBookingCreated,
)
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
    BookingsProtocol,
)
from backend.apps.booking.types import BookingStatusTypes, BookingTypes
from backend.apps.booking.validators.protocols import (
    CompletedCreatedSpaceBookingProtocol,
    CompletedCreatedVenueBookingProtocol,
    RefundPreparationProtocol,
)
from backend.apps.chat.stores.protocols import ChatMessageProtocol
from backend.apps.order.models import OrderModel
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order_item.models import OrderItemModel
from backend.main import settings


@pytest.mark.asyncio
class TestSignals:
    _booking_record = {
        'booking_id': 6,
        'venue_id': None,
        'space_id': 6,
        'week_number': 1,
        'day_number': 1,
        'slot_start': datetime.now(),
        'slot_end': datetime.now(),
        'space_configuration_id': 1,
        'attendees': 12,
        'reservation_time': 30,
        'order_cancellation_time': None,
        'ts_reservation_end': datetime.now() + timedelta(days=1),
        'is_reservation_extended': False,
        'meeting_name': None,
        'is_afterpay_requested': True,
        'meeting_description': None,
        'booking_status': BookingStatusTypes.PENDING,
        'booking_type': BookingTypes.OFFER,
        'offer_validity_time': None,
        'is_visible': True,
    }

    _order_record = {
        'order_id': 12,
        'order_status': OrderStatusTypes.PENDING,
        'order_subtotal': 400.0,
        'service_fee': 40.0,
        'vat_total': 50.0,
        'order_total_vat_excl': 450.0,
        'order_total': 500.0,
        'order_state': OrderStateTypes.PAYMENT_PENDING,
        'ts_order_cancellation_dl': datetime.now() + timedelta(days=2),
        'payment_link': 'http://aLH8gf.ZZ',
        'order_dispute_th': 24,
    }

    _order_item_record = {
        'order_item_id': 13,
        'order_id': 15,
        'booking_id': 1,
        'reference_id': 11,
        'order_item_type': 'SERVICE',
        'invoice_id': None,
        'payment_id': None,
        'credit_note_id': None,
        'payout_id': None,
        'replacement_id': None,
        'order_item_price': 10.0,
        'service_fee_rate': settings.DEFAULT_SERVICE_FEE_RATE,
        'service_fee': 1.0,
        'vat_rate': 9,
        'vat': 1.11,
        'discount': 0,
        'order_item_total': 12.1,
        'quantity': 1,
        'order_item_status': 'CANCELLED',
        'order_item_description': 'BTMe3X12yMi4fQ',
    }

    def _get_specific_booking_protocol(self):
        return BookingProtocol(booking=BookingModel(**self._booking_record))

    def _get_updated_booking_protocol(self):
        return BookingProtocol(booking=BookingModel(**self._booking_record))

    def _get_completed_created_booking_by_space(self):
        return CompletedCreatedSpaceBookingProtocol(
            booking=BookingModel(**self._booking_record),
            order=OrderModel(**self._order_record),
            order_items=[OrderItemModel(**self._order_item_record)],
        )

    def _get_completed_created_booking_by_venue(self):
        return CompletedCreatedVenueBookingProtocol(
            booking=BookingModel(**self._booking_record),
            order=OrderModel(**self._order_record),
            order_items=[OrderItemModel(**self._order_item_record)],
        )

    @staticmethod
    def _get_extracted_booking_id_protocol():
        return ExtractedBookingIdProtocol(booking_id=1)

    def _get_bookings_protocol(self):
        return BookingsProtocol(
            bookings=[BookingModel(**self._booking_record)]
        )

    @staticmethod
    def _get_refund_preparation_protocol():
        return RefundPreparationProtocol(
            is_refunding_allowed=False, payment_id=None, refund_body=None
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Read, '_get_specific_booking_protocol', GraphOutroProtocol),
            (
                SpaceBookingCreated,
                '_get_completed_created_booking_by_space',
                OutroProtocol,
            ),
            (
                VenueBookingCreated,
                '_get_completed_created_booking_by_venue',
                OutroProtocol,
            ),
            (Updated, '_get_updated_booking_protocol', GraphOutroProtocol),
            (
                RefundChecked,
                '_get_refund_preparation_protocol',
                GraphOutroProtocol,
            ),
            (
                Listed,
                '_get_bookings_protocol',
                GraphOutroProtocol,
            ),
            (
                BookingIdRead,
                '_get_extracted_booking_id_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        if signal_class == Updated:
            chat_message_protocol = ChatMessageProtocol(
                chat=None, message=None, is_message_sent=False
            )
            signal_.input(chat_message_protocol)
            assert not signal_.is_active()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()
        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert result.is_ready
