"""
backend.tests.booking.test_stores
"""

import enum
from datetime import datetime, timedelta

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
    ExtractedBookingUpdateFieldsProtocol,
    ExtractedBookingHashProtocol,
    ExtractedBookingFieldsProtocol,
    ExtractedCalculationDetailsProtocol,
    ExtractedBookingCancellationFieldsProtocol,
    ExtractedBookingEditModeProtocol,
    ExtractedBookingOverviewFilterProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.approved_booking import ApprovedBooking
from backend.apps.booking.stores.booking_calculation import (
    BookingCalculation,
    PreliminaryBookingCalculation,
)
from backend.apps.booking.stores.calculated_booking_type import (
    CalculatedBookingType,
)
from backend.apps.booking.stores.cancelled_booking import CancelledBooking
from backend.apps.booking.stores.all_bookings import AllUserBookings
from backend.apps.booking.stores.declined_booking import DeclinedBookingRequest
from backend.apps.booking.stores.deleted_bookings import (
    DeletedBookingsOnChangeRequestCreation,
)
from backend.apps.booking.stores.deleted_original_booking import (
    DeletedOriginalBooking,
    CancelledOriginalBooking,
)
from backend.apps.booking.stores.force_cancel import ForceCancel
from backend.apps.booking.stores.original_booking import OriginalBooking
from backend.apps.booking.stores.protocols import (
    BookingsProtocol,
    BookingCalculationProtocol,
    BookingTypeProtocol,
    OriginalBookingProtocol,
)
from backend.apps.booking.stores.deleted_draft_booking import (
    DeletedDraftBooking,
)
from backend.apps.booking.stores.booking_renewal_time import BookingRenewalTime
from backend.apps.booking.stores.protocols import (
    BookingRenewalTimeProtocol,
    BookingProtocol,
)
from backend.apps.booking.stores.replacement_booking import ReplacementBooking
from backend.apps.booking.stores.specific_booking import (
    SpecificBooking,
    SpecificBookingByHash,
)
from backend.apps.booking.stores.submitted_free_booking import (
    SubmittedFreeBooking,
)
from backend.apps.booking.types import (
    BookingTypes,
    BookingStatusTypes,
)
from backend.apps.booking.validators.models import (
    BookingInputModel,
    PreliminaryBookingCalculationsInputModel,
    RefundInputModel,
    BookingUpdateModel,
    BookingEditModeModel,
)
from backend.apps.booking.validators.protocols import (
    RefundBookingProtocol,
    RefundPreparationProtocol,
    AllowedCancellationProtocol,
    AllowedFreeBookingProtocol,
    AllowedBookingDecliningProtocol,
)
from backend.apps.booking.validators.refunded_booking import RefundBooking
from backend.apps.booking_account.types import BookingAccountRelationTypes
from backend.apps.coupon.extractors.protocols import ExtractedCouponIdProtocol
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.invoice.models import InvoiceModel
from backend.apps.invoice.stores.protocols import InvoiceProtocol
from backend.apps.invoice.types import InvoiceTypes
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.types import OrderItemTypes, OrderItemStatuses
from backend.apps.order_item.validators.models import (
    OrderItemInputModel,
    OrderItemPreliminaryCalculationInputModel,
)
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.space.types import SpaceBookingTypes
from backend.main import settings
from backend.tests.conftest import not_raises, REFUND_ID, PAYMENT_ID
from backend.tests.coupon import COUPON_MOCK
from backend.utils.exceptions import (
    ConflictStateError,
    NotFoundError,
    RecordUpdatingError,
)
from backend.apps.booking.stores.updated_booking_status import (
    UpdatedBookingStatus,
)
from backend.apps.booking.stores.protocols import BookingIdProtocol
from backend.apps.payment.stores.protocols import (
    PaymentInfoProtocol,
    PaymentServiceProtocol,
)
from backend.apps.payment.mappings.protocols import (
    PaymentToBookingStatusProtocol,
)


BOOKING_START = datetime.now() + timedelta(days=5)
BOOKING_END = BOOKING_START + timedelta(hours=4)
BOOKING_ID = 1
WEEK = 50
MONTH = 1
VALID_BOOKING_VENUE_FIELDS = {
    'venue_id': 1,
    'booking_start': int(BOOKING_START.timestamp()),
    'booking_end': int(BOOKING_END.timestamp()),
    'offer_validity_time': 30,
}
VALID_SPACE_BOOKING_FIELDS = {
    'space_id': 1,
    'space_configuration_id': 1,
    'booking_start': int(BOOKING_START.timestamp()),
    'booking_end': int(BOOKING_END.timestamp()),
    'attendees': 2,
    'offer_validity_time': 30,
}
INVALID_BOOKING_SPACE_FIELDS = {
    'space_id': 1,
    'space_configuration_id': 1,
    'booking_start': 1575999999,
    'booking_end': 1575999999,
    'attendees': 20000,
}

INVALID_BOOKING_VENUE_FIELDS = {
    'venue_id': 1,
    'space_configuration_id': 1,
    'booking_end': 1575999999,
    'attendees': 20000,
}

BOOKING_WITH_ORDER_ITEMS = {
    'booking_id': 1,
    'venue_id': None,
    'space_id': 111,
    'week_number': 10,
    'day_number': 4,
    'slot_start': datetime.now(),
    'slot_end': datetime.now(),
    'space_configuration_id': 3,
    'attendees': 27,
    'reservation_time': 300,
    'order_cancellation_time': None,
    'ts_reservation_end': datetime.now(),
    'is_reservation_extended': False,
    'offer_validity_time': 30,
    'meeting_name': None,
    'meeting_description': None,
    'booking_status': 'PENDING',
    'booking_type': 'REQUEST',
    'cancellation_reason': None,
    'is_visible': True,
    'order_items': [
        {
            'order_item_id': 194,
            'order_id': 1,
            'booking_id': 1,
            'reference_id': None,
            'order_item_type': 'CUSTOM',
            'invoice_id': None,
            'payment_id': None,
            'credit_note_id': None,
            'payout_id': None,
            'replacement_id': 60,
            'order_item_price': 100.0,
            'service_fee_rate': 15,
            'service_fee': 15.0,
            'vat_rate': 21,
            'vat': 21.0,
            'order_item_total': 140.0,
            'quantity': 50,
            'order_item_status': 'PENDING',
            'order_item_description': None,
        }
    ],
}


@pytest.mark.asyncio
class TestAllBookings:
    @staticmethod
    async def _get_account(conn, test_case):
        rel_type = (
            BookingAccountRelationTypes.PAYER.value
            if test_case == 'user_is_payer'
            else BookingAccountRelationTypes.BOOKER.value
        )

        account = await conn.fetchrow(
            """
            select  a.*, null as organisation_id
            from    account a
            join    rel_booking_account rba on a.account_id = rba.account_id
                    and rba.relation_type = $1::bookingaccountrelationtypes
            join    booking b on rba.booking_id = b.booking_id
            where   a.account_state = 'BOOKER'::accountstates
            and     b.booking_type <> 'OFFER'::bookingtypes
            and     b.is_on_dispute is false
            and     b.is_visible is true
            order by random()
            limit   1;
            """,
            rel_type,
        )
        assert account

        if test_case == 'user_is_host':
            account = await conn.fetchrow(
                """
                select  a.*, aor.organisation_id, r.role_type
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    booking b on o.organisation_id = b.organisation_id
                join    "role" r on aor.role_id = r.role_id
                where   a.account_state = 'VENDOR'::accountstates
                and     b.is_on_dispute is false
                and     b.is_visible is true
                and     b.booking_type <> 'OFFER'::bookingtypes
                order by random()
                limit   1;
                """
            )
            assert account

        if test_case == 'should_not_see_invisible_bookings':
            await conn.execute(
                """
                with bookings as (
                    select  b.booking_id
                    from    booking b
                    join    rel_booking_account rba on b.booking_id = rba.booking_id
                    where   rba.account_id = $1
                )
                update  booking b
                set     is_visible = false
                where   b.booking_id in (select booking_id from bookings);
                """,
                account['account_id'],
            )
        elif test_case == 'should_not_see_deleted_bookings':
            await conn.execute(
                """
                with bookings as (
                    select  b.booking_id
                    from    booking b
                    join    rel_booking_account rba on b.booking_id = rba.booking_id
                    where   rba.account_id = $1
                )
                update  booking b
                set     is_deleted = true
                where   b.booking_id in (select booking_id from bookings);
                """,
                account['account_id'],
            )
        elif test_case == 'should_not_see_bookings_on_dispute':
            await conn.execute(
                """
                with bookings as (
                    select  b.booking_id
                    from    booking b
                    join    rel_booking_account rba on b.booking_id = rba.booking_id
                    where   rba.account_id = $1
                )
                update  booking b
                set     is_on_dispute = true
                where   b.booking_id in (select booking_id from bookings);
                """,
                account['account_id'],
            )
        elif test_case == 'should_not_see_pending_change_requests':
            await conn.execute(
                """
                with bookings as (
                    select  b.booking_id
                    from    booking b
                    join    rel_booking_account rba on b.booking_id = rba.booking_id
                    where   rba.account_id = $1
                )
                update  booking b
                set     is_on_change_mode = true
                where   b.booking_id in (select booking_id from bookings);
                """,
                account['account_id'],
            )

        return AccountModel(**account)

    @staticmethod
    def _get_extracted_booking_overview_filter_protocol(test_case):
        date_start = None
        date_end = None

        if test_case in [
            'user_is_booker_and_date_filter_applied',
            'user_is_host_and_date_filter_applied',
        ]:
            date_start = datetime.now().strftime('%d-%m-%Y')
            date_end = (datetime.now() + timedelta(days=120)).strftime(
                '%d-%m-%Y'
            )

        return ExtractedBookingOverviewFilterProtocol(
            date_start=date_start,
            date_end=date_end,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_is_booker',
            'user_is_booker_and_date_filter_applied',
            'user_is_payer',
            'user_is_host',
            'user_is_host_and_date_filter_applied',
            'should_not_see_invisible_bookings',
            'should_not_see_deleted_bookings',
            'should_not_see_bookings_on_dispute',
            'should_not_see_pending_change_requests',
        ],
    )
    async def test_all_bookings(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        account = await self._get_account(conn, test_case)
        req = make_mocked_request('POST', '/')
        req['account'] = account

        store = AllUserBookings(request=req)

        extracted_booking_overview_filter_protocol = (
            self._get_extracted_booking_overview_filter_protocol(test_case)
        )
        store.input(extracted_booking_overview_filter_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, BookingsProtocol)
        assert bool(result.bookings) == (
            test_case
            in (
                'user_is_booker',
                'user_is_booker_and_date_filter_applied',
                'user_is_payer',
                'user_is_host',
                'user_is_host_and_date_filter_applied',
            )
        )


@pytest.mark.asyncio
class TestSpecificBooking:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn, test_case):
        if test_case == 'invalid_booking_id':
            booking_id = 999999
        else:
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                join    "space" s on b.space_id = s.space_id
                join    venue v on s.venue_id = v.venue_id
                where   b.is_deleted is false
                order by random()
                limit 1;
                """
            )
        assert booking_id

        if test_case == 'booking_is_deleted':
            await conn.execute(
                """
                update  booking
                set     is_deleted = true
                where   booking_id = $1;
                """,
                booking_id,
            )

        if test_case == 'valid_booking_id_with_booking_id_protocol':
            return BookingIdProtocol(booking_id=booking_id)
        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_id', not_raises(Exception)),
            (
                'valid_booking_id_with_booking_id_protocol',
                not_raises(Exception),
            ),
            ('invalid_booking_id', pytest.raises(NotFoundError)),
            ('booking_is_deleted', pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificBooking()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn, test_case)
        )
        store.input(extracted_booking_id_protocol)
        assert store.is_active()
        booking_id = extracted_booking_id_protocol.booking_id

        with expected_error:
            result = await store.output()
            assert isinstance(result, BookingProtocol)

            assert result.booking
            assert result.booking.booking_id == booking_id
            assert not result.booking.origin_id
            assert result.booking.tech_slot_end
            assert result.booking.tech_slot_start


@pytest.mark.asyncio
class TestSpecificBookingByHash:
    @staticmethod
    async def _get_extracted_booking_hash_protocol(conn, test_case):
        if test_case == 'invalid_booking_hash':
            booking_hash = 'aaaaaaaa'
        else:
            booking_hash = await conn.fetchval(
                """
                select  booking_hash
                from    booking
                where   is_deleted is false
                order by random()
                limit 1;
                """
            )

        if test_case == 'booking_is_deleted':
            await conn.execute(
                """
                update  booking
                set     is_deleted = true
                where   booking_hash = $1;
                """,
                booking_hash,
            )

        assert booking_hash
        return ExtractedBookingHashProtocol(booking_hash=booking_hash)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_hash', not_raises(Exception)),
            ('invalid_booking_hash', pytest.raises(NotFoundError)),
            ('booking_is_deleted', pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_booking_by_hash(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificBookingByHash()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_hash_protocol = (
            await self._get_extracted_booking_hash_protocol(conn, test_case)
        )
        store.input(extracted_booking_hash_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, BookingProtocol)
            assert result.booking
            assert (
                result.booking.booking_hash
                == extracted_booking_hash_protocol.booking_hash
            )


@pytest.mark.asyncio
class TestApprovedBooking:
    @staticmethod
    async def _get_booking_id(conn, test_case):
        booking_id = await conn.fetchval(
            """
            select      b.booking_id
            from        booking b
            join        "order" o on b.booking_id = o.booking_id
            join        order_item oi on b.booking_id = oi.booking_id
            join        "space" s on b.space_id = s.space_id
            where       booking_status = 'PENDING'::bookingstatuses
            and         booking_type = 'REQUEST'::bookingtypes
            and         extract(epoch from ((booking_start - now()) / 60)) > 4320
            and         s.is_active is true
            order by random()
            limit       1;
            """
        )
        assert booking_id

        if test_case in (
            'pending_booking_request',
            'pending_prospect_booking_request',
        ):
            await conn.execute(
                """
                update  booking b
                set     booking_start = now() + interval '5 days'
                ,       booking_end = now() + interval '5 days 30 minutes'
                ,       slot_start = now() + interval '5 days'
                ,       slot_end = now() + interval '5 days 30 minutes'
                where   b.booking_id = $1
                """,
                booking_id,
            )
        elif (
            test_case == 'pending_booking_request_with_short_reservation_time'
        ):
            await conn.execute(
                """
                update  booking b
                set     booking_start = now() + interval '1 hour'
                ,       booking_end = now() + interval '1 hour 30 minutes'
                ,       slot_start = now() + interval '1 hour'
                ,       slot_end = now() + interval '1 hour 30 minutes'
                where   b.booking_id = $1
                """,
                booking_id,
            )

        if test_case == 'booking_is_direct':
            booking_id = await conn.fetchval(
                """
                select      b.booking_id
                from        booking b
                join        "order" o on b.booking_id = o.booking_id
                join        order_item oi on b.booking_id = oi.booking_id
                where       booking_status = 'PENDING'::bookingstatuses
                and         booking_type = 'DIRECT'::bookingtypes
                order by random()
                limit       1;
                """
            )
            assert booking_id

        if test_case == 'pending_booking_request_has_normal_coupon':
            await conn.execute(
                """
                update  booking b
                set     booking_meta = jsonb_build_object(
                            'coupon', jsonb_build_object(
                                'account_id', 1,
                                'coupon_id', 1,
                                'coupon_code', 'code',
                                'starts_from', now(),
                                'usage_limit', 10,
                                'times_applied', 0,
                                'times_used', 0,
                                'discount_percentage', 10,
                                'is_active', true,
                                'is_multi_use', false,
                                'ts_created', now()
                            ),
                            'venue_working_time', '{}'::int[]
                        )
                where  b.booking_id = $1
                """,
                booking_id,
            )
        elif test_case == 'pending_booking_request_has_free_coupon':
            await conn.execute(
                """
                update  booking b
                set     booking_meta = jsonb_build_object(
                            'coupon', jsonb_build_object(
                                'account_id', 1,
                                'coupon_id', 1,
                                'coupon_code', 'code',
                                'starts_from', now(),
                                'usage_limit', 10,
                                'times_applied', 0,
                                'times_used', 0,
                                'discount_percentage', 100,
                                'is_active', true,
                                'is_multi_use', false,
                                'ts_created', now()
                            ),
                            'venue_working_time', '{}'::int[]
                        )
                where  b.booking_id = $1
                """,
                booking_id,
            )

            await conn.execute(
                """
                update  "order" o
                set     order_total = 0
                where   o.booking_id = $1
                """,
                booking_id,
            )

        return booking_id

    @staticmethod
    async def _get_space_protocol(conn, booking_id, test_case):
        space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            join    booking b on s.space_id = b.space_id
            where   b.booking_id = $1;
            """,
            booking_id,
        )
        assert space

        space = SpaceModel(**space)

        if test_case == 'pending_prospect_booking_request':
            await conn.execute(
                """
                update  "space" s
                set     is_prospect = true
                where   s.space_id = $1
                """,
                space.space_id,
            )
            space.is_prospect = True

        return SpaceProtocol(space=space)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('pending_booking_request', not_raises(Exception)),
            (
                'pending_booking_request_has_normal_coupon',
                not_raises(Exception),
            ),
            ('pending_booking_request_has_free_coupon', not_raises(Exception)),
            (
                'pending_booking_request_with_short_reservation_time',
                not_raises(Exception),
            ),
            ('pending_prospect_booking_request', not_raises(Exception)),
            ('booking_is_direct', pytest.raises(RecordUpdatingError)),
            ('approved_change_request_total_is_same', not_raises(Exception)),
            ('approved_change_request_total_lower', not_raises(Exception)),
            ('approved_change_request_total_higher', not_raises(Exception)),
            (
                'approved_change_request_has_unpaid_origin',
                not_raises(Exception),
            ),
        ],
    )
    async def test_approved_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = ApprovedBooking()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        booking_id = await self._get_booking_id(conn, test_case)
        booking_id_protocol = ExtractedBookingIdProtocol(booking_id=booking_id)

        specific_order = SpecificOrderByBookingId()
        specific_order.input(db_protocol_rollback)
        specific_order.input(booking_id_protocol)
        specific_order_protocol = await specific_order.output()

        store.input(specific_order_protocol)
        assert not store.is_active()

        space_protocol = await self._get_space_protocol(
            conn, booking_id, test_case
        )
        store.input(space_protocol)
        assert not store.is_active()

        specific_booking = SpecificBooking()
        specific_booking.input(db_protocol_rollback)
        specific_booking.input(booking_id_protocol)
        specific_booking_protocol = await specific_booking.output()

        store.input(specific_booking_protocol)
        assert store.is_active()

        original_booking = None
        if test_case in (
            'approved_change_request_total_is_same',
            'approved_change_request_total_lower',
            'approved_change_request_total_higher',
            'approved_change_request_has_unpaid_origin',
        ):
            booking_status = BookingStatusTypes.PAID.value
            if test_case == 'approved_change_request_has_unpaid_origin':
                booking_status = BookingStatusTypes.PENDING.value

            # link original booking
            original_booking = await conn.fetchrow(
                """
                select  b.booking_id
                ,       b.booking_status
                ,       o.order_total
                ,       o.order_state
                ,       o.order_status
                ,       oi.order_item_status
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on b.booking_id = oi.booking_id
                where   b.booking_id <> $1
                and     b.booking_status = $2::bookingstatuses
                and     b.booking_type = 'REQUEST'::bookingtypes
                limit   1;
                """,
                booking_id,
                booking_status,
            )
            assert original_booking

            await conn.execute(
                """
                update  booking b
                set     origin_id = $1
                ,       is_on_change_mode = true
                where   b.booking_id = $2;
                """,
                original_booking['booking_id'],
                booking_id,
            )
            original_order_total = original_booking['order_total']

            if test_case == 'approved_change_request_total_is_same':
                approved_order_total = original_order_total
            elif test_case == 'approved_change_request_total_lower':
                approved_order_total = original_order_total - 1
            else:
                approved_order_total = original_order_total + 1

            await conn.execute(
                """
                update  "order" o
                set     order_total = $1
                where   o.booking_id = $2;
                """,
                approved_order_total,
                booking_id,
            )

        with expected_error:
            result = await store.output()
            assert isinstance(result, BookingProtocol)

            order = await conn.fetchrow(
                """
                select  o.*
                from    "order" o
                join    booking b on o.booking_id = b.booking_id
                where   b.booking_id = $1;
                """,
                booking_id,
            )

            order_items = await conn.fetch(
                """
                select  oi.*
                from    order_item oi
                join    booking b on oi.booking_id = b.booking_id
                where   b.booking_id = $1;
                """,
                booking_id,
            )

            if test_case in (
                'pending_booking_request_has_free_coupon',
                'pending_prospect_booking_request',
            ):
                assert result.booking.booking_status == BookingStatusTypes.PAID
                assert result.booking.can_be_edited

                # check the order details
                assert order['order_status'] == OrderStatusTypes.PAID
                assert order['order_state'] == OrderStateTypes.PAID

                # check the order item details
                for item in order_items:
                    assert item['order_item_status'] == OrderItemStatuses.PAID

                    if test_case == 'pending_booking_request_has_free_coupon':
                        assert item['discount_applied']
                    else:
                        assert not item['discount_applied']
            elif test_case in (
                'approved_change_request_total_is_same',
                'approved_change_request_total_lower',
            ):
                assert (
                    result.booking.booking_status
                    == original_booking['booking_status']
                )
                assert not result.booking.can_be_edited

                # check the order details
                assert (
                    order['order_status'] == original_booking['order_status']
                )
                assert order['order_state'] == original_booking['order_state']

                # check the order item details
                for item in order_items:
                    assert (
                        item['order_item_status']
                        == original_booking['order_item_status']
                    )
            else:
                assert (
                    result.booking.booking_status == BookingStatusTypes.PENDING
                )
                assert result.booking.can_be_edited

                # check the order details
                assert order['order_status'] == OrderStatusTypes.PENDING
                assert order['order_state'] == OrderStateTypes.PAYMENT_PENDING

                # check the order item details
                for item in order_items:
                    assert (
                        item['order_item_status'] == OrderItemStatuses.PENDING
                    )
                    assert not item['discount_applied']

            assert not result.booking.is_on_change_mode

            # check the order `ts_host_approval_action` column is filled
            assert (
                await conn.fetchval(
                    """
                    select ts_host_approval_action from "order" where booking_id = $1;
                    """,
                    booking_id,
                )
                is not None
            )

            # check ts_reservation_end column is filled correctly
            assert (
                (
                    result.booking.reservation_time
                    == settings.RESERVATION_DEFAULT_TIME
                )
                if test_case
                in (
                    'pending_booking_request',
                    'pending_prospect_booking_request',
                    'pending_booking_request_has_normal_coupon',
                    'pending_booking_request_has_free_coupon',
                    'approved_change_request_total_is_same',
                    'approved_change_request_total_lower',
                    'approved_change_request_total_higher',
                    'approved_change_request_has_unpaid_origin',
                )
                else (
                    result.booking.reservation_time
                    == (
                        await conn.fetchval(
                            """
                            select  extract(
                                        epoch from (
                                            b.booking_start at time zone get_timezone()
                                            -
                                            now() at time zone get_timezone()
                                        )
                                    ) / 60::int
                            from    booking b
                            join    "space" s on b.space_id = s.space_id
                            where   b.booking_id = $1;
                            """,
                            booking_id,
                        )
                    )
                )
            )

            # check space booking type is not changed
            if test_case == 'pending_prospect_booking_request':
                expected_space_booking_type = SpaceBookingTypes.DIRECT.value
            else:
                expected_space_booking_type = SpaceBookingTypes.MANUAL.value

            assert (
                await conn.fetchval(
                    """
                select  s.space_booking_type
                from    "space" s
                where   s.space_id = $1;
                """,
                    space_protocol.space.space_id,
                )
                == expected_space_booking_type
            )

            # check the organisation service fee is default
            assert (
                await conn.fetchval(
                    """
                select  o.service_fee
                from    organisation o
                join    booking b on b.organisation_id = o.organisation_id
                where   b.booking_id = $1;
                """,
                    booking_id,
                )
                == settings.DEFAULT_SERVICE_FEE_RATE
            )


@pytest.mark.asyncio
class TestBookingRenewalTime:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn, test_case):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "space" s on s.space_id = b.space_id
            join    venue v on v.venue_id = s.venue_id
            order by random()
            limit   1;
            """
        )
        assert booking_id

        if test_case == 'more_than_4_days_to_the_event':
            await conn.execute(
                """
                update  booking b
                set     booking_start = now() + interval '5 days'
                ,       booking_end = now() + interval '5 days 1 hour'
                ,       ts_reservation_end = now() + interval '4320 minutes'
                where   b.booking_id = $1;
                """,
                booking_id,
            )
        elif (
            test_case
            == 'more_than_3_days_12_hours_but_less_than_4_days_to_the_event'
        ):
            await conn.execute(
                """
                update  booking b
                set     booking_start = now() + interval '3 days 13 hours'
                ,       booking_end = now() + interval '3 days 14 hours'
                ,       ts_reservation_end = now() + interval '4320 minutes'
                where   b.booking_id = $1;
                """,
                booking_id,
            )
        elif (
            test_case
            == 'more_than_3_days_but_less_than_3_days_12_hours_to_the_event'
        ):
            await conn.execute(
                """
                update  booking b
                set     booking_start = now() + interval '3 days 5 hours'
                ,       booking_end = now() + interval '3 days 6 hours'
                ,       ts_reservation_end = now() + interval '4320 minutes'
                where   b.booking_id = $1;
                """,
                booking_id,
            )
        elif test_case == 'less_than_3_days_to_the_event':
            await conn.execute(
                """
                update  booking b
                set     booking_start = now() + interval '1 day'
                ,       booking_end = now() + interval '1 day 1 hour'
                ,       ts_reservation_end = now() + interval '1 day'
                where   b.booking_id = $1;
                """,
                booking_id,
            )
        elif test_case == 'booking_reservation_is_already_extended':
            await conn.execute(
                """
                update  booking b
                set     is_reservation_extended = true
                where   b.booking_id = $1;
                """,
                booking_id,
            )

        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @staticmethod
    def _get_valid_booking_update_fields_protocol(test_case):
        is_extended = test_case != 'no_reservation_time_extension_requested'
        return ExtractedBookingUpdateFieldsProtocol(
            booking_fields=BookingUpdateModel.model_validate(
                {'extend_reservation': is_extended}
            )
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'no_reservation_time_extension_requested',
            'more_than_4_days_to_the_event',
            'more_than_3_days_12_hours_but_less_than_4_days_to_the_event',
            'more_than_3_days_but_less_than_3_days_12_hours_to_the_event',
            'less_than_3_days_to_the_event',
            'booking_reservation_is_already_extended',
        ],
    )
    async def test_booking_renewal_time(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking_renewal_time = BookingRenewalTime()

        booking_renewal_time.input(db_protocol_rollback)
        assert not booking_renewal_time.is_active()

        booking_id_protocol = await self._get_extracted_booking_id_protocol(
            conn, test_case
        )
        booking_renewal_time.input(booking_id_protocol)
        assert not booking_renewal_time.is_active()

        booking_update_fields_protocol = (
            self._get_valid_booking_update_fields_protocol(test_case)
        )
        booking_renewal_time.input(booking_update_fields_protocol)
        assert booking_renewal_time.is_active()

        result = await booking_renewal_time.output()
        assert isinstance(result, BookingRenewalTimeProtocol)

        if test_case in (
            'no_reservation_time_extension_requested',
            'less_than_3_days_to_the_event',
            'booking_reservation_is_already_extended',
        ):
            assert not result.renewal_time
            assert not result.is_reservation_extended
        elif test_case == 'more_than_4_days_to_the_event':
            assert result.is_reservation_extended
            assert result.renewal_time == 1440  # 1 day
        elif (
            test_case
            == 'more_than_3_days_12_hours_but_less_than_4_days_to_the_event'
        ):
            assert result.is_reservation_extended
            assert result.renewal_time == 720  # 12 hours
        else:
            assert result.is_reservation_extended
            assert result.renewal_time < 720


class ForceCancelTestCase(enum.Enum):
    USER_HAS_PENDING_BOOKINGS = enum.auto()
    USER_HAS_NO_PENDING_BOOKINGS = enum.auto()
    NO_CANCELLATION_ASKED = enum.auto()


@pytest.mark.asyncio
class TestForceCancel:
    @staticmethod
    async def _get_extracted_booking_fields_protocol(conn, test_case):
        booking_id = None
        if test_case == 'canceled_specific_booking':
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                where   b.booking_status = 'PENDING'
                order by random()
                limit   1;
                """
            )
            assert booking_id

        booking_input = {
            'space_id': 1,
            'attendees': 2,
            'booking_start': f'{datetime.now():%Y-%m-%d %H:%M}',
            'booking_end': f'{(datetime.now() + timedelta(hours=1)):%Y-%m-%d %H:%M}',
            'force_cancel': test_case
            in ('no_booking_id_specified', 'canceled_specific_booking'),
            'booking_id_to_cancel': booking_id,
        }
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(booking_input)
        )

    @staticmethod
    def _get_extracted_booking_edit_mode_protocol(test_case):
        booking_edit_mode = None

        if test_case == 'booking_is_in_edit_mode':
            booking_edit_mode = BookingEditModeModel.model_validate(
                {
                    'booking_id': 1,
                }
            )

        return ExtractedBookingEditModeProtocol(
            booking_edit_mode=booking_edit_mode
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_has_no_pending_bookings_quota_reached',
            'no_booking_id_specified',
            'canceled_specific_booking',
            'booking_is_in_edit_mode',
        ],
    )
    async def test_force_cancel(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = ForceCancel()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_edit_mode_protocol = (
            self._get_extracted_booking_edit_mode_protocol(test_case)
        )
        store.input(extracted_booking_edit_mode_protocol)
        assert not store.is_active()

        extracted_booking_fields_protocol = (
            await self._get_extracted_booking_fields_protocol(conn, test_case)
        )
        store.input(extracted_booking_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, BookingProtocol)
        assert bool(result.booking) == (
            test_case in ('canceled_specific_booking',)
        )

        if test_case == 'canceled_specific_booking':
            assert (
                result.booking.booking_id
                == extracted_booking_fields_protocol.booking_fields.booking_id_to_cancel
            )
            assert (
                result.booking.booking_status == BookingStatusTypes.CANCELLED
            )


@pytest.fixture
def _payment_info_protocol(pending_order_record):
    order_id = pending_order_record.get('order_id')
    return PaymentInfoProtocol(
        order_id=order_id,
        booking_id=order_id,
        payment_status='pending',
        total_paid=100.0,
        is_refund=False,
    )


@pytest.fixture
def _payment_to_booking_status_protocol():
    return PaymentToBookingStatusProtocol(
        payment_status='paid', booking_status=BookingStatusTypes.PAID
    )


@pytest.fixture
async def _pending_booking_id(db_connected_protocol, pending_order_record):
    order_id = pending_order_record.get('order_id')

    booking_id = await db_connected_protocol.connection.fetchval_b(
        """
        select
            b.booking_id
        from
            booking as b
        inner join
            order_item as oi
        on
            oi.booking_id = b.booking_id and oi.order_id = :order_id
        limit 1;
        """,
        order_id=order_id,
    )
    return int(booking_id)


@pytest.mark.asyncio
class TestUpdatedBookingStatus:
    @staticmethod
    async def _get_booking(conn, test_case):
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   b.booking_status = 'PENDING'::bookingstatuses
            and     o.order_status = 'PENDING'::orderstatuses
            and     b.booking_type = 'DIRECT'::bookingtypes
            and     o.order_state = 'PAYMENT_PENDING'::orderstates
            order by random()
            limit   1;
            """
        )
        assert booking

        if test_case == 'passed_post_payment_booking_updated':
            await conn.execute(
                """
                update  booking b
                set     booking_status = 'PASSED'::bookingstatuses
                ,       is_afterpay_requested = true
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )
        return booking

    @pytest.mark.parametrize(
        'test_case',
        [
            'classic_paid_booking',
            'passed_post_payment_booking_updated',
            'no_booking_status_specified',
        ],
    )
    async def test_updated_booking_status(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = UpdatedBookingStatus()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        # get pending direct booking
        booking = await self._get_booking(conn, test_case)

        payment_info_protocol = PaymentInfoProtocol(
            payment_status='paid',
            order_id=booking['booking_id'],
            booking_id=booking['booking_id'],
            total_paid=100,
            is_refund=False,
        )
        store.input(payment_info_protocol)
        assert not store.is_active()

        payment_to_booking_status_protocol = PaymentToBookingStatusProtocol(
            payment_status='paid',
            booking_status=None
            if test_case == 'no_booking_status_specified'
            else BookingStatusTypes.PAID,
        )
        store.input(payment_to_booking_status_protocol)
        assert store.is_active()

        result = await store.output()

        assert isinstance(result, BookingIdProtocol)
        assert result.booking_id == booking['booking_id']
        new_booking_status = await conn.fetchval(
            """
            select  b.booking_status
            from    booking b
            where   b.booking_id = $1;
            """,
            booking['booking_id'],
        )

        if test_case == 'no_booking_status_specified':
            assert new_booking_status == BookingStatusTypes.PENDING
        elif test_case == 'passed_post_payment_booking_updated':
            assert new_booking_status == BookingStatusTypes.PASSED
        else:
            assert new_booking_status == BookingStatusTypes.PAID


@pytest.mark.asyncio
class TestDeletedDraftBooking:
    @staticmethod
    async def _get_customer_account_with_booking(conn):
        record = await conn.fetchrow(
            """
            with     selected_booking as (
                select  a.account_id, o.booking_id
                from    "order" o
                join    booking b on o.booking_id = b.booking_id
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                        and rba.relation_type = 'booker'::bookingaccountrelationtypes
                join    account a on rba.account_id = a.account_id
                where    o.ts_order_cancellation_dl > now()
                and      b.booking_type != 'OFFER'
                and      b.booking_start > now()
                order by random()
                limit    1
                ),
            updated_booking as (
                update booking
                set    booking_status = 'DRAFT'
                where  booking_id = (select booking_id from selected_booking)
            ),
            updated_order as (
                update "order"
                set    order_status = 'DRAFT'
                where  booking_id = (select booking_id from selected_booking)
            ),
            updated_order_item as (
                update order_item
                set    order_item_status = 'DRAFT'
                where  booking_id = (select booking_id from selected_booking)
            )
            select * from selected_booking;
            """,
        )
        assert record is not None
        account_id = record.get('account_id')
        booking_id = record.get('booking_id')
        return account_id, booking_id

    @staticmethod
    async def _get_account(conn, account_id):
        account = await conn.fetchrow(
            """
            select  a.*, null as role_type, null as organisation_id
            from    account a
            where   account_id = $1
            limit   1;
            """,
            account_id,
        )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_valid,expected_error',
        [
            (True, not_raises(Exception)),
            (False, pytest.raises(NotFoundError)),
        ],
    )
    async def test_deleted_draft_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        is_valid,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        (
            customer_id,
            booking_id,
        ) = await self._get_customer_account_with_booking(conn)

        req['account'] = await self._get_account(conn, customer_id)

        store = DeletedDraftBooking(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if not is_valid:
            booking_id = 99999
        extracted_booking_id_protocol = ExtractedBookingIdProtocol(
            booking_id=booking_id
        )
        store.input(extracted_booking_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, BookingProtocol)
            assert result.booking

            # check the booking is marked as deleted in the database
            booking = await conn.fetchrow(
                """
                select * from booking where booking_id = $1;
                """,
                booking_id,
            )
            assert booking
            assert booking.get('is_deleted')
            assert not booking.get('is_visible')
            assert not booking.get('can_be_edited')

            # check the order items marked as deleted
            order_items = await conn.fetch(
                """
                select * from order_item where booking_id = $1;
                """,
                booking_id,
            )
            for order_item in order_items:
                assert order_item.get('is_deleted')

            # check the order is marked deleted
            order = await conn.fetchrow(
                """
                select * from "order" where booking_id = $1;
                """,
                booking_id,
            )
            assert order.get('is_deleted')


@pytest.mark.asyncio
class TestBookingCalculation:
    @staticmethod
    async def _get_extracted_booking_fields_protocol(test_case, space_id):
        fields = {
            'space_id': space_id,
            'attendees': 2,
            'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
            'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
            'is_pending_for_discount': test_case
            == 'social_discount_is_requested',
        }

        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @staticmethod
    async def _get_extracted_order_item_fields_protocol(conn, space_id):
        # get space configuration
        configuration = await conn.fetchrow(
            """
            select  sc.*
            from    space_configuration sc
            join    "space" s on sc.space_id = s.space_id
            where   s.space_id = $1
            and     sc.is_default is true;
            """,
            space_id,
        )
        assert configuration
        configuration_id = configuration['configuration_id']

        # get any space service
        service = await conn.fetchrow(
            """
            select  ss.*
            from    system_service ss
            join    venue_service vs on ss.system_service_id = vs.system_service_id
            join    venue v on vs.venue_id = v.venue_id
            join    "space" s on v.venue_id = s.venue_id
            where   s.space_id = $1
            order by random()
            limit   1;
            """,
            space_id,
        )
        assert service
        service_id = service['system_service_id']

        order_items_list = [
            # space item
            OrderItemInputModel.model_validate(
                {
                    'reference_id': space_id,
                    'order_item_type': OrderItemTypes.SPACE.value,
                    'quantity': 1,
                }
            ),
            # configuration item
            OrderItemInputModel.model_validate(
                {
                    'reference_id': configuration_id,
                    'order_item_type': OrderItemTypes.CONFIGURATION.value,
                    'quantity': 1,
                }
            ),
            # service item
            OrderItemInputModel.model_validate(
                {
                    'reference_id': service_id,
                    'order_item_type': OrderItemTypes.SERVICE.value,
                    'quantity': 1,
                }
            ),
        ]

        return ExtractedOrderItemFieldsProtocol(
            order_item_fields=order_items_list
        )

    @staticmethod
    def _get_extracted_booking_edit_mode_protocol(test_case):
        return ExtractedBookingEditModeProtocol(
            booking_edit_mode={
                'booking_id': 1,
            }
            if test_case == 'is_on_edit_mode'
            else None
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'social_discount_is_requested',
            'social_discount_is_not_requested',
            'coupon_applied',
            'is_on_edit_mode',
        ],
    )
    async def test_booking_calculation(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        mocked_aiohttp_request['account'] = account_protocol.account

        store = BookingCalculation(request=mocked_aiohttp_request)

        # get space to be booked
        space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            where   s.is_active is true
            order by random()
            limit   1;
            """
        )
        assert space
        space_id = space['space_id']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_edit_mode_protocol = (
            self._get_extracted_booking_edit_mode_protocol(test_case)
        )
        store.input(extracted_booking_edit_mode_protocol)
        assert not store.is_active()

        extracted_booking_fields_protocol = (
            await self._get_extracted_booking_fields_protocol(
                test_case, space_id
            )
        )
        store.input(extracted_booking_fields_protocol)
        assert not store.is_active()

        extracted_order_item_fields_protocol = (
            await self._get_extracted_order_item_fields_protocol(
                conn, space_id
            )
        )
        store.input(extracted_order_item_fields_protocol)
        assert not store.is_active()

        coupon_id = None
        if test_case == 'coupon_applied':
            coupon = await conn.fetchrow(
                """
                insert into coupon(
                    space_id, coupon_code, starts_from, discount_percentage,
                    usage_limit, times_applied, is_active
                )
                select  $1
                ,       'ASQ'
                ,       now() - interval '10 minutes'
                ,       $2
                ,       1
                ,       1
                ,       true
                returning *;
                """,
                space_id,
                COUPON_MOCK['discount_percentage'],
            )
            assert coupon
            coupon_id = coupon['coupon_id']

            await conn.execute(
                """
                insert into rel_account_coupon(account_id, coupon_id, is_used)
                select  $1
                ,       $2
                ,       false;
                """,
                account_protocol.account.account_id,
                coupon_id,
            )

        extracted_coupon_id_protocol = ExtractedCouponIdProtocol(
            coupon_id=coupon_id
        )
        store.input(extracted_coupon_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, BookingCalculationProtocol)
        assert result.booking_calculation
        assert result.booking_calculation.order_items
        assert result.booking_calculation.configuration_price is not None
        assert result.booking_calculation.space_price
        assert result.booking_calculation.total_vat_excl
        assert result.booking_calculation.total_vat
        assert result.booking_calculation.subtotal
        assert result.booking_calculation.total_vat_incl
        assert result.booking_calculation.vat_21 is not None
        assert result.booking_calculation.vat_9 is not None
        assert result.booking_calculation.vat_rate is not None
        assert bool(result.booking_calculation.discount) == (
            test_case
            in (
                'social_discount_is_requested',
                'coupon_applied',
            )
        )
        assert result.booking_calculation.discount_rate is not None
        assert result.booking_calculation.service_fee_rate
        assert result.booking_calculation.service_fee_total
        assert (
            result.booking_calculation.is_reservations_limit_reached
            is not None
        )


@pytest.mark.asyncio
class TestPreliminaryBookingCalculation:
    @staticmethod
    async def _get_extracted_calculation_details_protocol(
        conn, test_case, space_id
    ):
        # get space configuration
        configuration = await conn.fetchrow(
            """
            select  sc.*
            from    space_configuration sc
            join    "space" s on sc.space_id = s.space_id
            where   s.space_id = $1
            and     sc.is_default is true;
            """,
            space_id,
        )
        assert configuration
        configuration_id = configuration['configuration_id']

        # get any space service
        service = await conn.fetchrow(
            """
            select  ss.*
            from    system_service ss
            join    venue_service vs on ss.system_service_id = vs.system_service_id
            join    venue v on vs.venue_id = v.venue_id
            join    "space" s on v.venue_id = s.venue_id
            where   s.space_id = $1
            order by random()
            limit   1;
            """,
            space_id,
        )
        assert service
        service_id = service['system_service_id']

        fields = {
            'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
            'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
            'is_discount_requested': test_case
            == 'social_discount_is_requested',
            'order_items': [
                OrderItemPreliminaryCalculationInputModel.model_validate(
                    {
                        'order_item_type': OrderItemTypes.SPACE.value,
                        'reference_id': space_id,
                    }
                ),
                OrderItemPreliminaryCalculationInputModel.model_validate(
                    {
                        'order_item_type': OrderItemTypes.CONFIGURATION.value,
                        'reference_id': configuration_id,
                    }
                ),
                OrderItemPreliminaryCalculationInputModel.model_validate(
                    {
                        'order_item_type': OrderItemTypes.SERVICE.value,
                        'reference_id': service_id,
                        'quantity': 1,
                    }
                ),
            ],
        }

        return ExtractedCalculationDetailsProtocol(
            preliminary_calculation_details=PreliminaryBookingCalculationsInputModel.model_validate(
                fields
            )
        )

    @staticmethod
    def _get_extracted_booking_edit_mode_protocol(test_case):
        return ExtractedBookingEditModeProtocol(
            booking_edit_mode={
                'booking_id': 1,
            }
            if test_case
            in (
                'is_on_edit_mode',
                'reservations_limit_not_reached_when_editing_booking',
            )
            else None
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'social_discount_is_requested',
            'social_discount_is_not_requested',
            'has_coupon_applied',
            'reservations_limit_reached',
            'reservations_limit_not_reached_when_editing_booking',
            'no_account',
            'is_on_edit_mode',
        ],
    )
    async def test_preliminary_booking_calculation(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        if test_case != 'no_account':
            mocked_aiohttp_request['account'] = account_protocol.account

        store = PreliminaryBookingCalculation(request=mocked_aiohttp_request)

        # get space to be booked
        space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    venue_service vs on v.venue_id = vs.venue_id
            join    system_service ss on vs.system_service_id = ss.system_service_id
            where   s.is_active is true
            order by random()
            limit   1;
            """
        )
        assert space
        space_id = space['space_id']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_edit_mode_protocol = (
            self._get_extracted_booking_edit_mode_protocol(test_case)
        )
        store.input(extracted_booking_edit_mode_protocol)
        assert not store.is_active()

        extracted_calculation_details_protocol = (
            await self._get_extracted_calculation_details_protocol(
                conn, test_case, space_id
            )
        )
        store.input(extracted_calculation_details_protocol)
        assert not store.is_active()

        coupon_id = None
        if test_case == 'has_coupon_applied':
            coupon = await conn.fetchrow(
                """
                insert into coupon(
                    space_id, coupon_code, starts_from, discount_percentage,
                    usage_limit, times_applied, is_active
                )
                select  $1
                ,       'ASQ'
                ,       now() - interval '10 minutes'
                ,       $2
                ,       1
                ,       1
                ,       true
                returning *;
                """,
                space_id,
                COUPON_MOCK['discount_percentage'],
            )
            assert coupon
            coupon_id = coupon['coupon_id']

            await conn.execute(
                """
                insert into rel_account_coupon(account_id, coupon_id, is_used)
                select  $1
                ,       $2
                ,       false;
                """,
                account_protocol.account.account_id,
                coupon_id,
            )

        extracted_coupon_id_protocol = ExtractedCouponIdProtocol(
            coupon_id=coupon_id
        )
        store.input(extracted_coupon_id_protocol)
        assert store.is_active()

        if test_case in (
            'reservations_limit_reached',
            'reservations_limit_not_reached_when_editing_booking',
            'is_on_edit_mode',
        ):
            _booking_id = await conn.fetchval(
                """
                with random_reservations as (
                    select  b.booking_id
                    from    booking b
                    join    rel_booking_account rba on b.booking_id = rba.booking_id
                    where   rba.account_id <> $1
                    and     b.booking_status = 'PENDING'::bookingstatuses
                    and     b.is_afterpay_requested is false
                    order   by random()
                    limit   5
                )
                update  rel_booking_account rba
                set     account_id = $1
                where   rba.booking_id in (select booking_id from random_reservations)
                returning rba.booking_id;
                """,
                account_protocol.account.account_id,
            )
            assert _booking_id

            if (
                test_case
                == 'reservations_limit_not_reached_when_editing_booking'
            ):
                await conn.execute(
                    """
                    update  booking b
                    set     is_on_change_mode = true
                    where   b.booking_id = $1;
                    """,
                    _booking_id,
                )

        result = await store.output()
        assert isinstance(result, BookingCalculationProtocol)
        assert result.booking_calculation
        assert result.booking_calculation.order_items
        assert result.booking_calculation.configuration_price is not None
        assert result.booking_calculation.space_price
        assert result.booking_calculation.total_vat_excl
        assert result.booking_calculation.total_vat
        assert result.booking_calculation.subtotal
        assert result.booking_calculation.total_vat_incl
        assert result.booking_calculation.vat_21 is not None
        assert result.booking_calculation.vat_9 is not None
        assert result.booking_calculation.vat_rate is not None
        assert bool(result.booking_calculation.discount) == (
            test_case
            in (
                'social_discount_is_requested',
                'has_coupon_applied',
            )
        )
        assert result.booking_calculation.discount_rate is not None
        if test_case == 'has_coupon_applied':
            assert (
                result.booking_calculation.discount_rate
                == COUPON_MOCK['discount_percentage']
            )
        assert result.booking_calculation.service_fee_rate
        assert result.booking_calculation.service_fee_total
        assert bool(
            result.booking_calculation.is_reservations_limit_reached
        ) == (test_case == 'reservations_limit_reached')
        assert (
            result.booking_calculation.reservations_limit
            == settings.RESERVATIONS_LIMIT
        )


@pytest.mark.asyncio
class TestRefundBooking:
    @staticmethod
    def _get_refund_preparation_protocol(is_refunding_allowed):
        refund_body = {
            'amount': {'currency': 'EUR', 'value': ('%.2f' % 500.0)},
            'metadata': {'order_id': '1'},
        }
        refund_body = RefundInputModel.model_validate(refund_body)
        return RefundPreparationProtocol(
            is_refunding_allowed=is_refunding_allowed,
            payment_id=PAYMENT_ID if is_refunding_allowed else None,
            refund_body=refund_body,
        )

    @staticmethod
    def _get_created_invoice_protocol():
        invoice = {
            'invoice_year': 2020,
            'invoice_month': 7,
            'invoice_number': 1,
            'invoice_id': '2020-7/1',
            'invoice_type': InvoiceTypes.REFUND.value,
            'order_id': 1,
            'ts_created': datetime.now(),
        }
        return InvoiceProtocol(invoice=InvoiceModel(**invoice))

    @pytest.mark.parametrize(
        'is_refunding_allowed',
        [
            # Refunding is not allowed
            False,
            # Refunding is allowed
            True,
        ],
    )
    async def test_refunded_booking(
        self, mocked_mollie_client, is_refunding_allowed  # conftest fixture
    ):
        store = RefundBooking()

        payment_service_protocol = PaymentServiceProtocol(
            client=mocked_mollie_client
        )
        store.input(payment_service_protocol)
        assert not store.is_active()

        created_invoice_protocol = self._get_created_invoice_protocol()
        store.input(created_invoice_protocol)
        assert not store.is_active()

        refund_preparation_protocol = self._get_refund_preparation_protocol(
            is_refunding_allowed
        )
        store.input(refund_preparation_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, RefundBookingProtocol)
        assert result.is_refund_finished == is_refunding_allowed
        assert (result.refund_id == REFUND_ID) == is_refunding_allowed
        assert (result.refunded_total == 500.0) == is_refunding_allowed


@pytest.mark.asyncio
class TestCancelledBooking:
    @staticmethod
    async def _get_booking(conn, test_case):
        booking_status = BookingStatusTypes.PENDING.value
        booking_type = BookingTypes.DIRECT.value

        if test_case in (
            'booker_can_cancel_unpaid_booking_request',
            'host_can_cancel_unpaid_booking_request',
            'change_request_cancelled',
        ):
            booking_type = BookingTypes.REQUEST.value
        elif test_case in (
            'booker_can_cancel_paid_booking_within_cancellation_deadline',
            'booker_can_cancel_paid_booking_outside_cancellation_deadline',
            'host_can_cancel_paid_booking',
            'booker_can_cancel_free_booking',
            'host_can_cancel_free_booking',
        ):
            booking_status = BookingStatusTypes.PAID.value

        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account booker on booker.account_id = rba.account_id
            join    organisation o2 on b.organisation_id = o2.organisation_id
            join    account_organisation_role aor on booker.account_id = aor.account_id
            join    account vendor on vendor.account_id = aor.account_id
            where   booking_status = $1::bookingstatuses
            and     booking_type = $2::bookingtypes
            and     o.order_state is not null
            and     o.order_status = $1::text::orderstatuses
            and     o.order_total > 0
            limit   1;
            """,
            booking_status,
            booking_type,
        )
        assert booking

        return booking

    @staticmethod
    async def _prepare_booking(booking, conn, test_case):
        if (
            test_case
            == 'booker_can_cancel_paid_booking_within_cancellation_deadline'
        ):
            await conn.execute(
                """
                update  "order" o
                set     ts_order_cancellation_dl = now() + interval '1 day'
                ,       total_paid = 100.00
                where   o.booking_id = $1;
                """,
                booking.booking_id,
            )
        elif (
            test_case
            == 'booker_can_cancel_paid_booking_outside_cancellation_deadline'
        ):
            await conn.execute(
                """
                update  "order" o
                set     ts_order_cancellation_dl = now() - interval '1 day'
                ,       order_state = 'PAID'::orderstates
                where   o.booking_id = $1;
                """,
                booking.booking_id,
            )
        elif test_case in (
            'booker_can_cancel_free_booking',
            'host_can_cancel_free_booking',
        ):
            await conn.execute(
                """
                update  booking b
                set     booking_meta = jsonb_build_object(
                            'coupon', jsonb_build_object(
                                'account_id', 1,
                                'coupon_id', 1,
                                'coupon_code', 'code',
                                'starts_from', now(),
                                'usage_limit', 10,
                                'times_applied', 0,
                                'times_used', 0,
                                'discount_percentage', 100,
                                'is_active', true,
                                'is_multi_use', false,
                                'ts_created', now()
                            ),
                            'venue_working_time', '{}'::int[]
                        )
                where   b.booking_id = $1;
                """,
                booking.booking_id,
            )
            await conn.execute(
                """
                update  "order" o
                set     total_paid = 0
                ,       order_total = 0
                where   o.booking_id = $1;
                """,
                booking.booking_id,
            )

    @staticmethod
    async def _get_account(conn, booking_id, test_case):
        if test_case in (
            'booker_can_cancel_unpaid_reservation',
            'booker_can_cancel_unpaid_booking_request',
            'booker_can_cancel_paid_booking_within_cancellation_deadline',
            'booker_can_cancel_paid_booking_outside_cancellation_deadline',
            'booker_can_cancel_free_booking',
            'entire_booking_cancelled',
        ):
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                join    booking b on rba.booking_id = b.booking_id
                where   b.booking_id = $1
                limit   1;
                """,
                booking_id,
            )
            # fix possible account state issue in mock data
            await conn.execute(
                """
                update  account
                set     account_state = 'BOOKER'::accountstates
                where   account_id = $1;
                """,
                account['account_id'],
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.*
                ,       o.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    booking b on o.organisation_id = b.organisation_id
                where   b.booking_id = $1
                limit   1;
                """,
                booking_id,
            )
            # fix possible account state issue in mock data
            await conn.execute(
                """
                update  account
                set     account_state = 'VENDOR'::accountstates
                where   account_id = $1;
                """,
                account['account_id'],
            )

        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('booker_can_cancel_unpaid_reservation', not_raises(Exception)),
            ('host_can_cancel_unpaid_reservation', not_raises(Exception)),
            (
                'booker_can_cancel_unpaid_booking_request',
                not_raises(Exception),
            ),
            ('host_can_cancel_unpaid_booking_request', not_raises(Exception)),
            (
                'booker_can_cancel_paid_booking_within_cancellation_deadline',
                not_raises(Exception),
            ),
            (
                'booker_can_cancel_paid_booking_outside_cancellation_deadline',
                not_raises(Exception),
            ),
            ('host_can_cancel_paid_booking', not_raises(Exception)),
            ('booker_can_cancel_free_booking', not_raises(Exception)),
            ('host_can_cancel_free_booking', not_raises(Exception)),
            ('change_request_cancelled', not_raises(Exception)),
            ('entire_booking_cancelled', not_raises(Exception)),
            ('cancellation_not_allowed', pytest.raises(ConflictStateError)),
        ],
    )
    async def test_booking_cancellation(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        booking = await self._get_booking(conn, test_case)
        booking_id = booking['booking_id']
        req['account'] = await self._get_account(conn, booking_id, test_case)

        replacement_id = None
        if test_case == 'entire_booking_cancelled':
            replacement_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                where   b.booking_type = 'REQUEST'::bookingtypes
                and     b.booking_status = 'PENDING'::bookingstatuses
                and     b.is_deleted is false
                and     b.booking_id <> $1
                order by random()
                limit   1;
                """,
                booking_id,
            )
            assert replacement_id

            await conn.execute(
                """
                update  booking b
                set     origin_id = $1
                where   b.booking_id = $2;
                """,
                booking_id,
                replacement_id,
            )

        store = CancelledBooking(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_cancellation_fields_protocol = (
            ExtractedBookingCancellationFieldsProtocol(
                reason='Some reason',
                opted_out_as_prospect=False,
                only_updates=(test_case == 'change_request_cancelled'),
            )
        )
        store.input(extracted_booking_cancellation_fields_protocol)
        assert not store.is_active()

        booking_protocol = BookingProtocol(booking=BookingModel(**booking))
        store.input(booking_protocol)
        assert not store.is_active()

        refund_protocol = RefundBookingProtocol(
            is_refund_finished=False, refund_id=None, refunded_total=0.0
        )
        store.input(refund_protocol)

        allowed_cancellation_protocol = AllowedCancellationProtocol(
            is_cancellation_allowed=test_case != 'cancellation_not_allowed',
            denial_reasons=[],
        )

        store.input(allowed_cancellation_protocol)
        assert store.is_active()

        await self._prepare_booking(booking_protocol.booking, conn, test_case)

        with expected_error:
            result = await store.output()

            assert isinstance(result, BookingProtocol)
            assert result.booking
            assert result.booking.cancellation_reason
            assert (
                result.booking.booking_status
                == BookingStatusTypes.CANCELLED.value
            )
            assert bool(result.booking.is_deleted) == (
                test_case == 'change_request_cancelled'
            )

            order = await conn.fetchrow(
                """
                select * from "order" where booking_id = $1;
                """,
                booking_protocol.booking.booking_id,
            )
            assert order

            # check the order dispute deadline is always set to the cancellation point (no dispute allowed)
            assert order['ts_order_dispute_dl']

            if (
                test_case
                == 'booker_can_cancel_paid_booking_within_cancellation_deadline'
            ):
                # check the order status
                assert order['order_status'] == OrderStatusTypes.REFUNDED.value
                assert (
                    order['order_state']
                    == OrderStateTypes.CLOSED_BY_CUSTOMER.value
                )
            elif (
                test_case
                in (
                    'booker_can_cancel_paid_booking_outside_cancellation_deadline',
                )
                or test_case not in ('host_can_cancel_paid_booking',)
                and test_case in ('booker_can_cancel_free_booking',)
            ):
                # check the order status
                assert order['order_status'] == OrderStatusTypes.PAID.value
                assert (
                    order['order_state']
                    == OrderStateTypes.CLOSED_BY_CUSTOMER.value
                )
            elif test_case == 'host_can_cancel_free_booking':
                # check the order status
                assert order['order_status'] == OrderStatusTypes.PAID.value
                assert (
                    order['order_state']
                    == OrderStateTypes.CLOSED_BY_HOST.value
                )
            elif test_case == 'host_can_cancel_paid_booking':
                # check the order status
                assert order['order_status'] == OrderStatusTypes.REFUNDED.value
                assert (
                    order['order_state']
                    == OrderStateTypes.CLOSED_BY_HOST.value
                )
            else:
                assert (
                    order['order_status'] == OrderStatusTypes.CANCELLED.value
                )

            if test_case == 'entire_booking_cancelled':
                # check the replacement booking is also cancelled
                replacement_booking = await conn.fetchrow(
                    """
                    select  b.*
                    from    booking b
                    where   b.booking_id = $1;
                    """,
                    replacement_id,
                )
                assert replacement_booking
                assert (
                    replacement_booking['booking_status']
                    == BookingStatusTypes.CANCELLED.value
                )

                replacement_order = await conn.fetchrow(
                    """
                    select  o.*
                    from    "order" o
                    where   o.booking_id = $1;
                    """,
                    replacement_id,
                )
                assert replacement_order
                assert (
                    replacement_order['order_status']
                    == OrderStatusTypes.CANCELLED.value
                )
                assert (
                    replacement_order['order_state']
                    == OrderStateTypes.CLOSED_BY_CUSTOMER.value
                )

            # check the order `ts_host_decline_action` column
            assert (
                bool(
                    await conn.fetchval(
                        """
                        select ts_host_decline_action from "order" where booking_id = $1;
                        """,
                        booking_id,
                    )
                    is not None
                )
                == (
                    test_case
                    in (
                        'host_can_cancel_unpaid_booking_request',
                        'change_request_cancelled',
                    )
                )
            )


@pytest.mark.asyncio
class TestSubmittedFreeBooking:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn, test_case):
        if test_case == 'invalid_booking_id':
            booking_id = 99999
        else:
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                where   b.booking_type = 'DIRECT'::bookingtypes
                and     b.booking_status = 'PENDING'::bookingstatuses
                order by random()
                limit   1;
                """
            )
            assert booking_id

        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('submit_free_booking', not_raises(Exception)),
            (
                'free_booking_is_not_allowed',
                pytest.raises(RecordUpdatingError),
            ),
            ('invalid_booking_id', not_raises(Exception)),
        ],
    )
    async def test_submitted_free_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = SubmittedFreeBooking()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn, test_case)
        )
        store.input(extracted_booking_id_protocol)
        assert not store.is_active()

        allowed_free_booking_protocol = AllowedFreeBookingProtocol(
            is_allowed=test_case != 'free_booking_is_not_allowed'
        )
        store.input(allowed_free_booking_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, BookingProtocol)
            if test_case == 'invalid_booking_id':
                assert not result.booking
            else:
                assert result.booking
                assert (
                    result.booking.booking_id
                    == extracted_booking_id_protocol.booking_id
                )
                assert result.booking.booking_status == BookingStatusTypes.PAID

                order = await conn.fetchrow(
                    """
                    select  o.*
                    from    "order" o
                    join    booking b on o.booking_id = b.booking_id
                    where   b.booking_id = $1;
                    """,
                    result.booking.booking_id,
                )
                assert order
                assert order['order_status'] == OrderStatusTypes.PAID.value
                assert order['order_state'] == OrderStateTypes.PAID.value
                assert order['total_paid'] == 0

                order_items = await conn.fetch(
                    """
                    select  oi.*
                    from    order_item oi
                    join    booking b on oi.booking_id = b.booking_id
                    where   b.booking_id = $1;
                    """,
                    result.booking.booking_id,
                )
                assert order_items
                for item in order_items:
                    assert (
                        item['order_item_status']
                        == OrderItemStatuses.PAID.value
                    )
                    assert item['payment_id']
                    assert item['discount_applied']


@pytest.mark.asyncio
class TestOriginalBooking:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            where   b.is_deleted is false
            and     b.booking_id > 500
            order by random()
            limit   1;
            """
        )
        assert booking_id

        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_with_one_change_request',
            'booking_with_many_change_requests',
            'booking_with_no_changes',
            'booking_with_deleted_origin',
        ],
    )
    async def test_original_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = OriginalBooking()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn)
        )
        store.input(extracted_booking_id_protocol)
        assert store.is_active()
        booking_id = extracted_booking_id_protocol.booking_id

        origin_id = None
        if test_case in (
            'booking_with_one_change_request',
            'booking_with_deleted_origin',
        ):
            origin_id = await conn.fetchval(
                """
                update  booking b
                set     origin_id = (
                            select  b.booking_id
                            from    booking b
                            join    "space" s on b.space_id = s.space_id
                            join    venue v on s.venue_id = v.venue_id
                            where   b.is_deleted is false
                            and     b.booking_id < $1
                            order by random()
                            limit   1
                        )
                where   b.booking_id = $1
                returning b.origin_id;
                """,
                booking_id,
            )

            if test_case == 'booking_with_deleted_origin':
                await conn.execute(
                    """
                    update  booking b
                    set     is_deleted = true
                    where   b.booking_id = $1;
                    """,
                    origin_id,
                )
        elif test_case == 'booking_with_many_change_requests':
            first_origin_id = await conn.fetchval(
                """
                update  booking b
                set     origin_id = (
                            select  b.booking_id
                            from    booking b
                            join    "space" s on b.space_id = s.space_id
                            join    venue v on s.venue_id = v.venue_id
                            where   b.is_deleted is false
                            and     b.booking_id < $1
                            order by random()
                            limit   1
                        )
                where   b.booking_id = $1
                returning b.origin_id;
                """,
                booking_id,
            )
            origin_id = await conn.fetchval(
                """
                update  booking b
                set     origin_id = (
                            select  b.booking_id
                            from    booking b
                            join    "space" s on b.space_id = s.space_id
                            join    venue v on s.venue_id = v.venue_id
                            where   b.is_deleted is false
                            and     b.booking_id < $1
                            order by random()
                            limit   1
                        )
                where   b.booking_id = $1
                returning b.origin_id;
                """,
                first_origin_id,
            )

        result = await store.output()
        assert isinstance(result, BookingProtocol)

        if test_case not in (
            'booking_with_no_changes',
            'booking_with_deleted_origin',
        ):
            assert result.booking
            assert result.booking.origin_id is None
            assert result.booking.booking_id == origin_id
        else:
            assert not result.booking


@pytest.mark.asyncio
class TestReplacementBooking:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            where   b.is_deleted is false
            and     b.booking_id < 500
            order by random()
            limit   1;
            """
        )
        assert booking_id

        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_with_one_change_request',
            'booking_with_many_change_requests',
            'booking_with_no_changes',
            'booking_with_deleted_replacement',
        ],
    )
    async def test_replacement_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = ReplacementBooking()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn)
        )
        store.input(extracted_booking_id_protocol)
        assert store.is_active()
        booking_id = extracted_booking_id_protocol.booking_id

        origin_id = None
        replacement_id = None
        if test_case in (
            'booking_with_one_change_request',
            'booking_with_deleted_replacement',
        ):
            replacement_id = await conn.fetchval(
                """
                with random_replacement as (
                    select  b.booking_id
                    from    booking b
                    join    "space" s on b.space_id = s.space_id
                    join    venue v on s.venue_id = v.venue_id
                    where   b.is_deleted is false
                    and     b.booking_id > $1
                    order by random()
                    limit   1
                )
                update  booking b
                set     origin_id = $1
                from    random_replacement rr
                where   b.booking_id = rr.booking_id
                returning b.booking_id;
                """,
                booking_id,
            )
            origin_id = booking_id

            if test_case == 'booking_with_deleted_replacement':
                await conn.execute(
                    """
                    update  booking b
                    set     is_deleted = true
                    where   b.booking_id = $1;
                    """,
                    replacement_id,
                )
        elif test_case == 'booking_with_many_change_requests':
            first_replacement_id = await conn.fetchval(
                """
                with random_replacement as (
                    select  b.booking_id
                    from    booking b
                    join    "space" s on b.space_id = s.space_id
                    join    venue v on s.venue_id = v.venue_id
                    where   b.is_deleted is false
                    and     b.booking_id > $1
                    order by random()
                    limit   1
                )
                update  booking b
                set     origin_id = $1
                from    random_replacement rr
                where   b.booking_id = rr.booking_id
                returning b.booking_id;
                """,
                booking_id,
            )
            replacement = await conn.fetchrow(
                """
                with random_replacement as (
                    select  b.booking_id
                    from    booking b
                    join    "space" s on b.space_id = s.space_id
                    join    venue v on s.venue_id = v.venue_id
                    where   b.is_deleted is false
                    and     b.booking_id > $1
                    order by random()
                    limit   1
                )
                update  booking b
                set     origin_id = $1
                from    random_replacement rr
                where   b.booking_id = rr.booking_id
                returning b.booking_id, b.origin_id;
                """,
                first_replacement_id,
            )
            replacement_id = replacement['booking_id']
            origin_id = replacement['origin_id']

        result = await store.output()
        assert isinstance(result, BookingProtocol)

        if test_case not in (
            'booking_with_no_changes',
            'booking_with_deleted_replacement',
        ):
            assert result.booking
            assert result.booking.origin_id == origin_id
            assert result.booking.booking_id == replacement_id
        else:
            assert not result.booking


@pytest.mark.asyncio
class TestCalculatedBookingType:
    @staticmethod
    async def _get_coupon_protocol():
        return CouponProtocol(coupon=None)

    @staticmethod
    async def _get_extracted_booking_edit_mode_protocol(conn, test_case):
        booking_edit_mode = None

        if test_case == 'original_booking_is_unpaid_reservation':
            booking_edit_mode = {
                'booking_id': (
                    await conn.fetchval(
                        """
                        select  b.booking_id
                        from    booking b
                        where   b.booking_type = 'DIRECT'::bookingtypes
                        and     b.booking_status = 'PENDING'::bookingstatuses
                        and     b.is_deleted is false
                        order by random()
                        limit   1;
                        """
                    )
                )
            }
        elif test_case == 'deep_original_booking_is_unpaid_reservation':
            direct_bookings = await conn.fetch(
                """
                select  b.booking_id
                from    booking b
                where   b.booking_type = 'DIRECT'::bookingtypes
                and     b.booking_status = 'PENDING'::bookingstatuses
                limit   3;
                """
            )
            assert len(direct_bookings) == 3

            original_booking_id = direct_bookings[0]['booking_id']
            first_change_id = direct_bookings[1]['booking_id']
            second_change_id = direct_bookings[2]['booking_id']

            await conn.execute(
                """
                update  booking b
                set     origin_id = $1
                where   b.booking_id = $2;
                """,
                original_booking_id,
                first_change_id,
            )

            await conn.execute(
                """
                update  booking b
                set     origin_id = $1
                where   b.booking_id = $2;
                """,
                first_change_id,
                second_change_id,
            )

            booking_edit_mode = {'booking_id': second_change_id}
        elif test_case == 'original_booking_is_unpaid_booking_request':
            booking_edit_mode = {
                'booking_id': (
                    await conn.fetchval(
                        """
                        select  b.booking_id
                        from    booking b
                        where   b.booking_type = 'REQUEST'::bookingtypes
                        and     b.booking_status = 'PENDING'::bookingstatuses
                        and     b.is_deleted is false
                        order by random()
                        limit   1;
                        """
                    )
                )
            }
        elif test_case == 'original_booking_is_cancelled_direct_booking':
            booking_edit_mode = {
                'booking_id': (
                    await conn.fetchval(
                        """
                        select  b.booking_id
                        from    booking b
                        where   b.booking_type = 'DIRECT'::bookingtypes
                        and     b.booking_status = 'CANCELLED'::bookingstatuses
                        and     b.is_deleted is false
                        order by random()
                        limit   1;
                        """
                    )
                )
            }
        elif test_case == 'original_booking_is_paid_direct_booking':
            booking_edit_mode = {
                'booking_id': (
                    await conn.fetchval(
                        """
                        select  b.booking_id
                        from    booking b
                        where   b.booking_type = 'DIRECT'::bookingtypes
                        and     b.booking_status = 'PAID'::bookingstatuses
                        and     b.is_deleted is false
                        order by random()
                        limit   1;
                        """
                    )
                )
            }

        return ExtractedBookingEditModeProtocol(
            booking_edit_mode=booking_edit_mode
        )

    @staticmethod
    def _get_extracted_booking_fields_protocol(test_case):
        fields = {
            'attendees': 2,
            'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
            'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
            'is_pending_for_discount': False,
        }

        if test_case == 'social_discount_is_requested':
            fields['is_pending_for_discount'] = True

        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        space_type = SpaceBookingTypes.DIRECT.value

        if test_case == 'space_is_manual':
            space_type = SpaceBookingTypes.MANUAL.value

        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            where   s.space_booking_type = $1::spacebookingtypes
            order by random()
            limit   1;
            """,
            space_type,
        )
        assert space_id

        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            # must be direct
            'space_is_direct',
            'original_booking_is_unpaid_reservation',
            'original_booking_is_cancelled_direct_booking',
            'deep_original_booking_is_unpaid_reservation',
            # must be request
            'space_is_manual',
            'social_discount_is_requested',
            'original_booking_is_unpaid_booking_request',
            'original_booking_is_paid_direct_booking',
        ],
    )
    async def test_calculated_booking_type(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = CalculatedBookingType()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        coupon_protocol = await self._get_coupon_protocol()
        store.input(coupon_protocol)
        assert not store.is_active()

        extracted_booking_edit_mode_protocol = (
            await self._get_extracted_booking_edit_mode_protocol(
                conn, test_case
            )
        )
        store.input(extracted_booking_edit_mode_protocol)
        assert not store.is_active()

        extracted_booking_fields_protocol = (
            self._get_extracted_booking_fields_protocol(test_case)
        )
        store.input(extracted_booking_fields_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, BookingTypeProtocol)

        if test_case in (
            'space_is_direct',
            'original_booking_is_unpaid_reservation',
            'deep_original_booking_is_unpaid_reservation',
            'original_booking_is_cancelled_direct_booking',
        ):
            assert result.booking_type == BookingTypes.DIRECT
        else:
            assert result.booking_type == BookingTypes.REQUEST


@pytest.mark.asyncio
class TestDeletedOriginalBooking:
    @staticmethod
    async def _get_booking_protocol(conn, test_case):
        if test_case == 'no_origin_id':
            return BookingProtocol(booking=None)

        if test_case == 'original_booking_is_unpaid_request':
            booking = await conn.fetchrow(
                """
                select  b.*, o.order_total
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on o.order_id = oi.order_id
                where   b.booking_status = 'PENDING'::bookingstatuses
                and     o.order_state = 'PAYMENT_PENDING'::orderstates
                and     o.order_status = 'PENDING'::orderstatuses
                and     b.origin_id is null
                order by random()
                limit   1;
                """
            )
        else:
            booking = await conn.fetchrow(
                """
                select  b.*, o.order_total
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on o.order_id = oi.order_id
                where   b.booking_status = 'PAID'::bookingstatuses
                and     o.order_state = 'PAID'::orderstates
                and     o.order_status = 'PAID'::orderstatuses
                and     b.origin_id is null
                order by random()
                limit   1;
                """
            )
        assert booking
        booking_model = BookingModel(**booking)

        # get replacement booking ID
        replacement_booking = await conn.fetchrow(
            """
            select  b.booking_id, o.order_total
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   b.booking_id != $1
            and     b.booking_status = 'PENDING'::bookingstatuses
            limit   1;
            """,
            booking_model.booking_id,
        )
        assert replacement_booking['booking_id']

        await conn.execute(
            """
            update  booking b
            set     origin_id = $1
            where   b.booking_id = $2;
            """,
            booking_model.booking_id,
            replacement_booking['booking_id'],
        )

        if test_case == 'original_booking_is_paid_and_total_is_equal':
            order_total = booking['order_total']
        elif test_case in (
            'original_booking_is_paid_and_total_is_lower',
            'original_booking_is_unpaid_request',
        ):
            order_total = booking['order_total'] + 1
        else:
            order_total = booking['order_total'] - 1

        await conn.execute(
            """
            update  "order" o
            set     order_total = $1
            where   o.booking_id = $2;
            """,
            order_total,
            replacement_booking['booking_id'],
        )

        return BookingProtocol(booking=booking_model)

    @staticmethod
    def _get_refund_booking_protocol(test_case):
        is_finished = False
        refund_id = None
        refunded_total = 0.0

        if test_case == 'original_booking_is_paid_and_total_is_higher':
            is_finished = True
            refund_id = 'some_refund_id'
            refunded_total = 100.0

        return RefundBookingProtocol(
            is_refund_finished=is_finished,
            refund_id=refund_id,
            refunded_total=refunded_total,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'no_origin_id',
            'original_booking_is_paid_and_total_is_equal',
            'original_booking_is_paid_and_total_is_higher',
            'original_booking_is_paid_and_total_is_lower',
            'original_booking_is_unpaid_request',
        ],
    )
    async def test_deleted_original_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = DeletedOriginalBooking()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        refund_booking_protocol = self._get_refund_booking_protocol(test_case)
        store.input(refund_booking_protocol)
        assert not store.is_active()

        approved_booking_protocol = await self._get_booking_protocol(
            conn, test_case
        )
        store.input(approved_booking_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, OriginalBookingProtocol)

        if test_case in (
            'original_booking_is_paid_and_total_is_equal',
            'original_booking_is_paid_and_total_is_higher',
            'original_booking_is_unpaid_request',
        ):
            original_booking = await conn.fetchrow(
                """
                select  b.booking_status
                ,       o.order_status
                ,       o.order_state
                ,       oi.order_item_status
                ,       b.is_deleted as is_booking_deleted
                ,       o.is_deleted as is_order_deleted
                ,       b.is_on_change_mode as is_booking_on_change_mode
                ,       o.is_on_change_mode as is_order_on_change_mode
                ,       o.refunded_total
                ,       oi.refund_id
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on o.order_id = oi.order_id
                where   b.booking_id = $1
                limit   1;
                """,
                result.booking.booking_id,
            )
            assert original_booking

            assert (
                result.booking.booking_status == BookingStatusTypes.CANCELLED
            )
            assert not result.booking.can_be_edited
            assert (
                original_booking['order_state']
                == OrderStateTypes.CLOSED_BY_HOST.value
            )
            assert (
                original_booking['order_item_status']
                == OrderItemStatuses.CANCELLED.value
            )
            assert original_booking['is_booking_deleted']
            assert original_booking['is_order_deleted']
            assert not original_booking['is_booking_on_change_mode']
            assert not original_booking['is_order_on_change_mode']

            # check refund details
            if test_case == 'original_booking_is_paid_and_total_is_higher':
                assert original_booking['refunded_total'] == 100.0
                assert original_booking['refund_id']
                assert (
                    original_booking['order_status']
                    == OrderStatusTypes.REFUNDED.value
                )
            else:
                assert not original_booking['refunded_total']
                assert not original_booking['refund_id']
                assert (
                    original_booking['order_status']
                    == OrderStatusTypes.CANCELLED.value
                )
        else:
            assert not result.booking


@pytest.mark.asyncio
class TestCancelledOriginalBooking:
    @staticmethod
    async def _get_payment_info_protocol(conn, test_case):
        payment_status = 'paid'
        order_id, booking_id = 1, 1
        is_refund = False
        total_paid = 0

        if test_case == 'payment_is_not_paid':
            payment_status = 'open'
        elif test_case == 'payment_is_refund':
            is_refund = True

        if test_case in (
            'has_no_original_booking',
            'has_original_booking',
        ):
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                where   b.origin_id is null
                order by random()
                limit   1;
                """
            )
            assert booking_id
            order_id = booking_id

            if test_case == 'has_original_booking':
                # set original booking
                await conn.execute(
                    """
                    update  booking b
                    set     origin_id = (
                                select  b2.booking_id
                                from    booking b2
                                where   b2.origin_id is null
                                and     b2.booking_status = 'PAID'::bookingstatuses
                                and     b2.booking_id <> $1
                                order by random()
                                limit   1
                            )
                    where   b.booking_id = $1;
                    """,
                    booking_id,
                )

        return PaymentInfoProtocol(
            payment_status=payment_status,
            order_id=order_id,
            booking_id=booking_id,
            total_paid=total_paid,
            is_refund=is_refund,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'payment_is_refund',
            'payment_is_not_paid',
            'has_no_original_booking',
            'has_original_booking',
        ],
    )
    async def test_cancelled_original_booking(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = CancelledOriginalBooking()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        payment_info_protocol = await self._get_payment_info_protocol(
            conn, test_case
        )
        store.input(payment_info_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, OriginalBookingProtocol)

        if test_case == 'has_original_booking':
            assert result.booking
            assert (
                result.booking.booking_status == BookingStatusTypes.CANCELLED
            )
            assert not result.booking.can_be_edited

            origin = await conn.fetchrow(
                """
                select  b.booking_status
                ,       b.is_deleted as is_booking_deleted
                ,       o.order_status
                ,       o.order_state
                ,       o.is_deleted as is_order_deleted
                ,       oi.order_item_status
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on o.order_id = oi.order_id
                where   b.booking_id = $1;
                """,
                result.booking.booking_id,
            )
            assert (
                origin['booking_status'] == BookingStatusTypes.CANCELLED.value
            )
            assert origin['is_booking_deleted']
            assert origin['order_status'] == OrderStatusTypes.CANCELLED.value
            assert (
                origin['order_state']
                == OrderStateTypes.CLOSED_BY_CUSTOMER.value
            )
            assert origin['is_order_deleted']
            assert (
                origin['order_item_status']
                == OrderItemStatuses.CANCELLED.value
            )
        else:
            assert not result.booking


@pytest.mark.asyncio
class TestDeletedBookingsOnChangeRequestCreation:
    @staticmethod
    async def _get_booking(conn, test_case):
        if test_case == 'no_booking':
            return None

        booking_type = BookingTypes.DIRECT.value
        booking_status = BookingStatusTypes.PENDING.value
        order_status = OrderStatusTypes.PENDING.value
        order_state = OrderStateTypes.PAYMENT_PENDING.value

        if test_case in (
            'can_cancel_other_pending_change_requests_for_booking_on_request',
        ):
            booking_type = BookingTypes.REQUEST.value
            order_state = OrderStateTypes.HOST_APPROVAL.value

        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on o.order_id = oi.order_id
            where   b.booking_status = $1::bookingstatuses
            and     b.booking_type = $2::bookingtypes
            and     o.order_state = $3::orderstates
            and     o.order_status = $4::orderstatuses
            and     b.origin_id is null
            order by random()
            limit   1;
            """,
            booking_status,
            booking_type,
            order_state,
            order_status,
        )
        assert booking
        return booking

    @pytest.mark.parametrize(
        'test_case',
        [
            'no_booking',
            'no_booking_origin_id',
            'can_cancel_other_pending_change_requests_for_booking_on_request',
            'can_cancel_other_pending_change_requests_for_direct_booking',
        ],
    )
    async def test_deleted_bookings_on_change_request_creation(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = DeletedBookingsOnChangeRequestCreation()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        booking_change = await self._get_booking(conn, test_case)
        booking_change = (
            BookingModel(**booking_change) if booking_change else None
        )

        bookings_to_cancel = []
        if test_case not in ('no_booking_origin_id', 'no_booking'):
            # add original booking
            original_booking_id = await conn.fetchval(
                """
                with random_booking(booking_id) as (
                    select  b.booking_id
                    from    booking b
                    where   b.booking_status = 'PENDING'::bookingstatuses
                    and     b.booking_type = 'REQUEST'::bookingtypes
                    and     b.is_deleted is false
                    and     b.booking_id <> $1
                    order by random()
                    limit   1
                )
                update  booking b
                set     origin_id = (select booking_id from random_booking)
                where   b.booking_id = $1
                returning b.origin_id;
                """,
                booking_change.booking_id,
            )
            assert original_booking_id
            assert original_booking_id != booking_change.booking_id

            # add other booking change that must be cancelled
            booking_change_that_must_be_cancelled = await conn.fetchval(
                """
                with random_booking(booking_id) as (
                    select  b.booking_id
                    from    booking b
                    where   b.booking_status = 'PENDING'::bookingstatuses
                    and     b.booking_type = 'REQUEST'::bookingtypes
                    and     b.is_deleted is false
                    and     b.booking_id <> $1
                    and     b.booking_id <> $2
                    order by random()
                    limit   1
                )
                update  booking b
                set     origin_id = $2
                where   b.booking_id = (select booking_id from random_booking)
                returning b.booking_id;
                """,
                booking_change.booking_id,
                original_booking_id,
            )
            assert booking_change_that_must_be_cancelled
            bookings_to_cancel.append(booking_change_that_must_be_cancelled)
            booking_change.origin_id = original_booking_id

            if (
                test_case
                == 'can_cancel_other_pending_change_requests_for_direct_booking'
            ):
                bookings_to_cancel.append(original_booking_id)

        booking_protocol = BookingProtocol(booking=booking_change)
        store.input(booking_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, BookingsProtocol)
        assert bool(result.bookings) == (
            test_case
            in [
                'can_cancel_other_pending_change_requests_for_booking_on_request',
                'can_cancel_other_pending_change_requests_for_direct_booking',
            ]
        )

        if result.bookings:
            # check previous pending change requests are cancelled
            previous_change_requests = await conn.fetch(
                """
                select  b.booking_status
                ,       b.origin_id
                ,       b.is_on_change_mode as is_booking_on_change_mode
                ,       b.is_deleted as is_booking_deleted
                ,       b.can_be_edited
                ,       b.is_visible
                ,       o.order_status
                ,       o.order_state
                ,       o.is_on_change_mode as is_order_on_change_mode
                ,       o.is_deleted as is_order_deleted
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                where   b.booking_id = any($1::bigint[])
                """,
                bookings_to_cancel,
            )
            assert previous_change_requests

            for booking in previous_change_requests:
                assert (
                    booking['booking_status']
                    == BookingStatusTypes.CANCELLED.value
                )
                assert not booking['origin_id']
                assert not booking['can_be_edited']
                assert not booking['is_booking_on_change_mode']
                assert not booking['is_visible']
                assert booking['is_booking_deleted']
                assert (
                    booking['order_status'] == OrderStatusTypes.CANCELLED.value
                )
                assert (
                    booking['order_state']
                    == OrderStateTypes.CLOSED_BY_CUSTOMER.value
                )
                assert booking['is_order_deleted']
                assert not booking['is_order_on_change_mode']

            # check the original booking details
            if (
                test_case
                == 'can_cancel_other_pending_change_requests_for_booking_on_request'
            ):
                original_booking = await conn.fetchrow(
                    """
                    select * from booking where booking_id = $1;
                    """,
                    booking_change.origin_id,
                )
                assert (
                    original_booking['booking_status']
                    == BookingStatusTypes.PENDING.value
                )
            elif (
                test_case
                == 'can_cancel_other_pending_change_requests_for_direct_booking'
            ):
                original_booking = await conn.fetchrow(
                    """
                    select * from booking where booking_id = $1;
                    """,
                    booking_change.origin_id,
                )
                assert (
                    original_booking['booking_status']
                    == BookingStatusTypes.CANCELLED.value
                )


@pytest.mark.asyncio
class TestDeclinedBookingRequest:
    @staticmethod
    async def _get_specific_booking_protocol(conn, test_case):
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    organisation o2 on b.organisation_id = o2.organisation_id
            join    account_organisation_role aor on o2.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            join    "space" s on b.space_id = s.space_id
            where   b.booking_status = 'PENDING'
            and     b.booking_type = 'REQUEST'
            and     s.is_active is true
            limit   1;
            """
        )
        assert booking

        if test_case == 'change_request_declining':
            await conn.execute(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id != b.booking_id
                            order by random()
                            limit 1
                        )
                ,       is_on_change_mode = true
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )

        # make booking_meta not null
        await conn.execute(
            """
            update  booking b
            set     booking_meta = (
                        '{"venue_working_time": [{"week_day": 1, "open_time": 540, "close_time": 1080}]}'::jsonb
                    )
            where   b.booking_id = $1
            """,
            booking['booking_id'],
        )
        return BookingProtocol(booking=BookingModel(**booking))

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('booking_cancellation_is_allowed', not_raises(Exception)),
            ('change_request_declining', not_raises(Exception)),
            (
                'user_is_opted_out_from_prospect_requests',
                not_raises(Exception),
            ),
            (
                'booking_cancellation_is_not_allowed',
                pytest.raises(ConflictStateError),
            ),
        ],
    )
    async def test_declined_booking_request(
        self,
        db_protocol_rollback,  # conftest fixture
        expected_error,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = DeclinedBookingRequest()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_cancellation_reason_protocol = (
            ExtractedBookingCancellationFieldsProtocol(
                reason='Some reason',
                opted_out_as_prospect=test_case
                == 'user_is_opted_out_from_prospect_requests',
            )
        )
        store.input(extracted_booking_cancellation_reason_protocol)
        assert not store.is_active()

        specific_booking_protocol = await self._get_specific_booking_protocol(
            conn, test_case
        )
        store.input(specific_booking_protocol)
        assert not store.is_active()

        allowed_declining_protocol = AllowedBookingDecliningProtocol(
            is_declining_allowed=(
                test_case != 'booking_cancellation_is_not_allowed'
            ),
            denial_reasons=[],
        )
        store.input(allowed_declining_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, BookingProtocol)
            assert result.booking.booking_status == 'DECLINED'
            assert bool(result.booking.is_deleted) == (
                test_case == 'change_request_declining'
            )
            assert not result.booking.is_on_change_mode

            # check the `ts_host_decline_action` order column is filled

            assert await conn.fetchval(
                """
                select ts_host_decline_action from "order" where booking_id = $1;
                """,
                result.booking.booking_id,
            )

            assert result.booking.booking_meta.is_opted_out == (
                test_case == 'user_is_opted_out_from_prospect_requests'
            )

            # check the space was deactivated if user opted out from future booking requests
            is_space_active = await conn.fetchval(
                """
                select  s.is_active
                from    "space" s
                where   s.space_id = $1;
                """,
                result.booking.space_id,
            )
            assert is_space_active == (
                test_case != 'user_is_opted_out_from_prospect_requests'
            )
