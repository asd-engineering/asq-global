"""
backend.tests.booking.test_booking_update
"""

import pytest

from datetime import datetime, timedelta

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
    ExtractedBookingUpdateFieldsProtocol,
    ExtractedBookingMeetingFieldsProtocol,
)
from backend.apps.booking.stores.updated_booking import UpdatedBooking
from backend.apps.booking.stores.protocols import (
    BookingRenewalTimeProtocol,
    BookingProtocol,
)
from backend.apps.booking.stores.updated_booking import UpdatedBookingMeeting
from backend.apps.booking.types import BookingStatusTypes, BookingTypes
from backend.apps.booking.validators.models import (
    BookingUpdateModel,
    BookingMeetingModel,
)
from backend.apps.booking.validators.protocols import (
    AllowedDisputeOpeningProtocol,
)
from backend.apps.order.types import OrderStateTypes
from backend.main import logger
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError, ConflictStateError


@pytest.mark.asyncio
class TestUpdatedBooking:
    @staticmethod
    async def _get_booking_id(db_protocol_rollback, is_on_dispute=False):
        conn = db_protocol_rollback.connection
        booking_id = await conn.fetchval(
            """
            select  booking_id
            from    booking
            join    "order" using(booking_id)
            order by random()
            limit   1;
            """,
        )
        assert booking_id

        if is_on_dispute:
            await conn.execute(
                """
                with updated_booking as (
                    update  booking b
                    set     booking_status = 'PASSED'::bookingstatuses
                    ,       booking_end = now() - interval '1 day'
                    ,       booking_start = now() - interval '1 day 1 hour'
                    where   b.booking_id = $1
                )
                update  "order" o
                set     ts_order_dispute_dl = now() + interval '1 hour'
                ,       order_status = 'PAID'::orderstatuses
                where   o.booking_id = $1;
                """,
                booking_id,
            )
        return booking_id

    @staticmethod
    def _get_extracted_booking_id_protocol(booking_id):
        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @staticmethod
    def _get_booking_renewal_time_protocol(is_extended=False):
        renewal_time = 30 if is_extended else 0
        return BookingRenewalTimeProtocol(
            is_reservation_extended=is_extended, renewal_time=renewal_time
        )

    @staticmethod
    def _get_valid_booking_update_fields_protocol(
        is_extended=False, is_on_dispute=False
    ):
        return ExtractedBookingUpdateFieldsProtocol(
            booking_fields=BookingUpdateModel.model_validate(
                {
                    'extend_reservation': is_extended,
                    'dispute_text': 'Configuration is wrong'
                    if is_on_dispute
                    else None,
                }
            )
        )

    @staticmethod
    def _get_allowed_dispute_opening_protocol(is_denied=False):
        return AllowedDisputeOpeningProtocol(
            is_dispute_allowed=not is_denied, denial_reasons=[]
        )

    @pytest.mark.parametrize(
        'is_fake_booking_id,is_extended,is_on_dispute,dispute_opening_denied,expected_error',
        [
            # Valid booking ID (not extended, not on dispute)
            (False, False, False, False, not_raises(Exception)),
            # Valid booking ID (is extended, not on dispute)
            (False, True, False, False, not_raises(Exception)),
            # Valid booking ID (not extended, is on dispute)
            (False, False, True, False, not_raises(Exception)),
            # Valid booking ID (not extended, is on dispute but dispute denied)
            (False, False, True, True, pytest.raises(ConflictStateError)),
            # Invalid booking ID - doesn't exist
            (True, False, False, False, pytest.raises(NotFoundError)),
        ],
    )
    async def test_updated_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        is_fake_booking_id,
        is_extended,
        is_on_dispute,
        dispute_opening_denied,
        expected_error,
    ):
        booking_id = (
            999999
            if is_fake_booking_id
            else await self._get_booking_id(
                db_protocol_rollback, is_on_dispute
            )
        )

        conn = db_protocol_rollback.connection
        initial_ts_reservation_end = await conn.fetchval(
            """
            select ts_reservation_end from booking where booking_id = $1
            """,
            booking_id,
        )

        updated_booking = UpdatedBooking()

        updated_booking.input(db_protocol_rollback)
        assert not updated_booking.is_active()

        extracted_booking_id_protocol = (
            self._get_extracted_booking_id_protocol(booking_id)
        )
        updated_booking.input(extracted_booking_id_protocol)
        assert not updated_booking.is_active()

        renewal_time_protocol = self._get_booking_renewal_time_protocol(
            is_extended
        )
        updated_booking.input(renewal_time_protocol)
        assert not updated_booking.is_active()

        allowed_dispute_opening_protocol = (
            self._get_allowed_dispute_opening_protocol(dispute_opening_denied)
        )
        updated_booking.input(allowed_dispute_opening_protocol)
        assert not updated_booking.is_active()

        booking_fields_protocol = (
            self._get_valid_booking_update_fields_protocol(
                is_extended, is_on_dispute
            )
        )
        updated_booking.input(booking_fields_protocol)
        assert updated_booking.is_active()

        with expected_error:
            result = await updated_booking.output()
            logger.debug(result)
            assert isinstance(result, BookingProtocol)
            assert result.booking

            # check the reservation time was extended
            new_ts_reservation_end = await conn.fetchval(
                """
                select ts_reservation_end from booking where booking_id = $1
                """,
                booking_id,
            )
            assert new_ts_reservation_end

            assert (
                initial_ts_reservation_end != new_ts_reservation_end
            ) == is_extended

            # check the dispute is opened
            assert result.booking.is_on_dispute == is_on_dispute


@pytest.mark.asyncio
class TestUpdatedBookingMeeting:
    @staticmethod
    async def _get_booking_id(conn, test_case):
        booking_type = BookingTypes.DIRECT.value

        if test_case == 'booking_request_with_afterpay':
            booking_type = BookingTypes.REQUEST.value

        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            where   b.booking_type = $1
            order by random()
            limit   1;
            """,
            booking_type,
        )

        if test_case == 'direct_booking_with_change_request':
            await conn.execute(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id != b.booking_id
                            and     b2.booking_status = 'PENDING'::bookingstatuses
                            and     b2.booking_type = 'DIRECT'::bookingtypes
                            order by random()
                            limit   1
                        )
                where   b.booking_id = $1;
                """,
                booking_id,
            )
        assert booking_id
        return booking_id

    @staticmethod
    def _get_extracted_booking_id_protocol(booking_id):
        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @staticmethod
    def _get_extracted_booking_meeting_fields_protocol(test_case):
        is_afterpay = test_case in (
            'direct_booking_with_afterpay',
            'booking_request_with_afterpay',
        )

        return ExtractedBookingMeetingFieldsProtocol(
            booking_meeting_fields=BookingMeetingModel.model_validate(
                {
                    'meeting_name': 'Blah-blah',
                    'is_afterpay_requested': is_afterpay,
                }
            )
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('updated_normal_booking', not_raises(Exception)),
            ('direct_booking_with_afterpay', not_raises(Exception)),
            ('booking_request_with_afterpay', not_raises(Exception)),
            ('direct_booking_with_change_request', not_raises(Exception)),
            ('booking_does_not_exist', pytest.raises(NotFoundError)),
        ],
    )
    async def test_updated_booking_meeting(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        store = UpdatedBookingMeeting()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        booking_id = (
            999999
            if test_case == 'booking_does_not_exist'
            else await self._get_booking_id(conn, test_case)
        )

        extracted_booking_id_protocol = (
            self._get_extracted_booking_id_protocol(booking_id)
        )
        store.input(extracted_booking_id_protocol)
        assert not store.is_active()

        extracted_booking_meeting_fields_protocol = (
            self._get_extracted_booking_meeting_fields_protocol(test_case)
        )
        store.input(extracted_booking_meeting_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, BookingProtocol)
            assert result.booking

            # get booking space
            space = await conn.fetchrow(
                """
                select  s.*
                from    "space" s
                where   s.space_id = $1;
                """,
                result.booking.space_id,
            )
            assert space
            host_approval_th = space['host_approval_th']

            # check the booking status was correctly set to 'PENDING'
            assert (
                result.booking.booking_status
                == BookingStatusTypes.PENDING.value
            )

            if test_case in (
                'updated_normal_booking',
                'direct_booking_with_change_request',
            ):
                assert result.booking.booking_type == BookingTypes.DIRECT
            else:
                assert result.booking.booking_type == BookingTypes.REQUEST

            assert result.booking.is_afterpay_requested == (
                test_case
                in (
                    'direct_booking_with_afterpay',
                    'booking_request_with_afterpay',
                )
            )
            assert (
                result.booking.reservation_time == host_approval_th * 60
            ) == (
                test_case
                in (
                    'direct_booking_with_afterpay',
                    'booking_request_with_afterpay',
                )
            )
            assert (
                # Diving by 100 is provided to cover the seconds difference between the DB query time and pytest
                int(result.booking.ts_reservation_end / 100)
                == int(
                    (
                        datetime.now() + timedelta(hours=1 * host_approval_th)
                    ).timestamp()
                    / 100
                )
            ) == (
                test_case
                in (
                    'direct_booking_with_afterpay',
                    'booking_request_with_afterpay',
                )
            )

            # get booking order
            order = await conn.fetchrow(
                """
                select  o.*
                from    "order" o
                where   o.booking_id = $1;
                """,
                result.booking.booking_id,
            )
            assert order
            assert (
                order['order_state'] == OrderStateTypes.HOST_APPROVAL.value
            ) == (
                test_case
                in (
                    'direct_booking_with_afterpay',
                    'booking_request_with_afterpay',
                )
            )

            if test_case == 'direct_booking_with_change_request':
                assert result.booking.origin_id
