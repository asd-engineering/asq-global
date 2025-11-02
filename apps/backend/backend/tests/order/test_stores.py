"""
backend.tests.order.test_stores
"""

from datetime import datetime, timedelta

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.booking_calculation import BookingCalculation
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingStatusTypes, BookingTypes
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
    ExtractedBookingFieldsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.validators.models import (
    BookingInputModel,
    BookingEditModeModel,
)
from backend.apps.coupon.extractors.protocols import ExtractedCouponIdProtocol
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order.extractors.protocols import ExtractedOrderIdProtocol
from backend.apps.order.stores.created_space_order import CreatedSpaceOrder
from backend.apps.order.stores.created_venue_order import CreatedVenueOrder
from backend.apps.order.stores.specific_order import (
    SpecificOrderByBookingId,
    SpecificOrderByOrderId,
)
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order.stores.updated_order_status import UpdatedOrderStatus
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.types import OrderItemTypes
from backend.apps.order_item.validators.models import OrderItemInputModel
from backend.apps.payment.mappings.payment_to_order_status import (
    PAYMENT_TO_ORDER_STATUSES,
)
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.apps.payment.mappings.protocols import (
    PaymentToOrderStatusProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


BOOKING_START = datetime.now() + timedelta(days=5)
BOOKING_END = BOOKING_START + timedelta(hours=4)
BOOKING_ID = 1
WEEK = 50
VALID_SPACE_BOOKING_FIELDS = {
    'space_id': 2,
    'space_configuration_id': 2,
    'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
    'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
    'attendees': 20,
}
VALID_VENUE_BOOKING_FIELDS = {
    'venue_id': 1,
    'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
    'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
    'offer_validity_time': 30,
    'order_cancellation_time': 30,
    'attendees': 20,
}


@pytest.mark.asyncio
class TestCreatedVenueOrder:
    @staticmethod
    async def _get_vendor_with_venue(conn):
        vendor_with_venue = await conn.fetchrow(
            """
            select   a.*, r.role_type, aor.organisation_id, v.venue_id
            from     account a
            join     account_organisation_role aor on a.account_id = aor.account_id
            join     "role" r on aor.role_id = r.role_id
            join     organisation o on aor.organisation_id = o.organisation_id
            join     venue v on o.organisation_id = v.organisation_id
            order by random()
            limit    1;
            """
        )
        assert vendor_with_venue
        vendor_with_venue = dict(vendor_with_venue)
        venue_id = vendor_with_venue.pop('venue_id')
        assert venue_id

        return AccountModel(**vendor_with_venue), venue_id

    @staticmethod
    async def _get_created_venue_booking_protocol(conn, venue_id):
        booking_id = await conn.fetchval(
            """
            with _selected_booking as (
                select  b.booking_id
                from    booking b
                where   b.booking_status = 'PENDING'
                order by random()
                limit   1
            ),
            _deleted_related_order as (
                delete from "order" o
                where   o.booking_id = (select booking_id from _selected_booking)
            )
            select  booking_id
            from    _selected_booking;
            """
        )
        assert booking_id

        record = {
            'booking_id': booking_id,
            'venue_id': venue_id,
            'space_id': None,
            'week_number': 2,
            'day_number': 14,
            'slot_start': datetime.now(),
            'slot_end': datetime.now(),
            'space_configuration_id': 1,
            'attendees': 5,
            'reservation_time': 30,
            'order_cancellation_time': None,
            'ts_reservation_end': datetime.now(),
            'is_reservation_extended': False,
            'is_afterpay_requested': False,
            'meeting_name': 'Ax1iClzJqDP8Vm',
            'meeting_description': None,
            'booking_status': BookingStatusTypes.PENDING,
            'booking_type': BookingTypes.DIRECT,
            'offer_validity_time': 9,
            'cancellation_reason': None,
            'is_visible': True,
        }
        return BookingProtocol(booking=BookingModel(**record))

    @pytest.mark.parametrize(
        'is_fake_venue,expected_error',
        [
            # Valid venue_id
            (False, not_raises(NotFoundError)),
            # Invalid venue_id
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_created_venue_order(
        self, db_protocol_rollback, is_fake_venue, expected_error
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        account, venue_id = await self._get_vendor_with_venue(conn)

        req['account'] = account

        created_order = CreatedVenueOrder(request=req)

        created_order.input(db_protocol_rollback)
        assert not created_order.is_active()

        if is_fake_venue:
            venue_id = 999999

        booking_fields = VALID_VENUE_BOOKING_FIELDS.copy()
        booking_fields['venue_id'] = venue_id
        booking_fields_protocol = ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel(**booking_fields)
        )
        created_order.input(booking_fields_protocol)
        assert not created_order.is_active()

        created_venue_booking_protocol = (
            await self._get_created_venue_booking_protocol(conn, venue_id)
        )
        created_venue_booking_protocol.booking.venue_id = venue_id
        created_order.input(created_venue_booking_protocol)
        assert created_order.is_active()

        with not_raises(NotFoundError):
            result = await created_order.output()

            assert isinstance(result, OrderProtocol)
            assert result.order

            # check the newly created order status is pending
            assert result.order.order_status == OrderStatusTypes.PENDING.value

            # check draft created order subtotal is 0.0
            assert result.order.order_subtotal == 0.0


@pytest.mark.asyncio
class TestCreatedSpaceOrder:
    @staticmethod
    async def _get_booking_calculation_protocol(
        db_protocol_rollback, space_id, configuration_id, service_id, req
    ):
        calculation_store = BookingCalculation(request=req)

        booking_input = {
            'space_id': space_id,
            'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
            'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
            'attendees': 1,
        }
        extracted_booking_fields_protocol = ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel(**booking_input)
        )
        calculation_store.input(extracted_booking_fields_protocol)

        order_items = [
            OrderItemInputModel(
                reference_id=space_id,
                order_item_type=OrderItemTypes.SPACE.value,
                quantity=1,
            ),
            OrderItemInputModel(
                reference_id=configuration_id,
                order_item_type=OrderItemTypes.CONFIGURATION.value,
                quantity=1,
            ),
            OrderItemInputModel(
                reference_id=service_id,
                order_item_type=OrderItemTypes.SERVICE.value,
                quantity=1,
            ),
        ]
        extracted_booking_edit_mode_protocol = (
            ExtractedBookingEditModeProtocol(booking_edit_mode=None)
        )
        calculation_store.input(extracted_booking_edit_mode_protocol)
        extracted_order_items_protocol = ExtractedOrderItemFieldsProtocol(
            order_item_fields=order_items
        )
        calculation_store.input(extracted_order_items_protocol)

        extracted_coupon_id_protocol = ExtractedCouponIdProtocol(
            coupon_id=None
        )
        calculation_store.input(extracted_coupon_id_protocol)

        calculation_store.input(db_protocol_rollback)
        assert calculation_store.is_active()

        return await calculation_store.output()

    @staticmethod
    async def _get_vendor_with_space(conn):
        vendor_with_space = await conn.fetchrow(
            """
            select  a.*, r.role_type, aor.organisation_id, s.space_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    "role" r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            join    space_configuration sc on s.space_id = sc.space_id
            join    venue_service vs on v.venue_id = vs.venue_id
            where   r.role_type = 'OWNER'::roletype
            order by random()
            limit   1;
            """
        )
        assert vendor_with_space
        vendor_with_space = dict(vendor_with_space)

        space_id = vendor_with_space.pop('space_id')
        assert space_id

        return AccountModel(**vendor_with_space), space_id

    @staticmethod
    async def _get_created_space_booking_protocol(conn, test_case):
        booking_type = BookingTypes.DIRECT.value

        if test_case in (
            'valid_space_id_booking_type_manual',
            'change_request',
        ):
            booking_type = BookingTypes.REQUEST.value

        booking = await conn.fetchrow(
            """
            with _selected_random_booking as (
                select      *
                from        booking
                where       space_id is not null
                and         slot_start is not null
                and         slot_end is not null
                order by    random()
                limit       1
            )
            update  booking b
            set     booking_status = 'DRAFT'
            ,       booking_type = $1::bookingtypes
            from    _selected_random_booking b2
            where   b.booking_id = b2.booking_id
            returning b.*
            """,
            booking_type,
        )
        assert booking
        booking = dict(booking)
        booking['booking_type'] = booking_type
        return BookingProtocol(booking=BookingModel(**booking))

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_space_id_booking_type_direct', not_raises(Exception)),
            ('valid_space_id_booking_type_manual', not_raises(Exception)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
            ('change_request', not_raises(Exception)),
            ('change_request_again', not_raises(Exception)),
        ],
    )
    async def test_created_space_order(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        account, space_id = await self._get_vendor_with_space(conn)

        req['account'] = account

        # get space configuration ID
        configuration_id = await conn.fetchval(
            """
            select  sc.configuration_id
            from    space_configuration sc
            join    "space" s on sc.space_id = s.space_id
            where   sc.is_default is true
            and     s.space_id = $1;
            """,
            space_id,
        )
        assert configuration_id

        # get space service ID
        service_id = await conn.fetchval(
            """
            select  ss.system_service_id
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
        assert service_id

        store = CreatedSpaceOrder(request=req)

        booking_calculation_protocol = (
            await self._get_booking_calculation_protocol(
                db_protocol_rollback,
                space_id,
                configuration_id,
                service_id,
                req,
            )
        )
        store.input(booking_calculation_protocol)
        assert not store.is_active()

        origin_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on o.booking_id = b.booking_id
            where   b.booking_status = 'PENDING'
            order by random()
            limit   1;
            """
        )
        assert origin_id

        extracted_booking_edit_mode_protocol = (
            ExtractedBookingEditModeProtocol(
                booking_edit_mode=BookingEditModeModel(
                    booking_id=origin_id,
                )
                if test_case in ('change_request', 'change_request_again')
                else None
            )
        )
        store.input(extracted_booking_edit_mode_protocol)
        assert not store.is_active()

        if test_case == 'invalid_space_id':
            space_id = 999999

        if test_case == 'change_request_again':
            await conn.execute(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id <> b.booking_id
                            and     b2.booking_status = 'PENDING'::bookingstatuses
                            order by random()
                            limit   1
                        )
                where   b.booking_id = $1
                """,
                origin_id,
            )

        created_booking_protocol = (
            await self._get_created_space_booking_protocol(conn, test_case)
        )
        created_booking_protocol.booking.space_id = space_id
        store.input(created_booking_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        booking_fields = VALID_SPACE_BOOKING_FIELDS.copy()
        booking_fields['space_id'] = space_id
        booking_fields_protocol = ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel(**booking_fields)
        )
        store.input(booking_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, OrderProtocol)
            assert result.order
            assert result.order.order_subtotal
            assert result.order.service_fee
            assert result.order.service_fee_total
            assert result.order.vat_total
            assert result.order.order_total_vat_excl
            assert result.order.order_total
            assert result.order.discount_total is not None

            # check the newly created order status is draft
            assert result.order.order_status == OrderStatusTypes.DRAFT.value

            assert (
                result.order.order_state
                == OrderStateTypes.PAYMENT_PENDING.value
                if test_case == 'valid_space_id_booking_type_direct'
                else OrderStateTypes.HOST_APPROVAL.value
            )

            # check the order ts_host_approval_dl is set correctly
            assert (result.order.ts_host_approval_dl is not None) == (
                test_case
                in ('valid_space_id_booking_type_manual', 'change_request')
            )

            # check the order dispute time is set from defaults
            assert result.order.order_dispute_th

            assert (
                bool(
                    await conn.fetchval(
                        """
                        select  is_on_change_mode
                        from    "order"
                        where   order_id = $1;
                        """,
                        result.order.order_id,
                    )
                )
                == (test_case in ('change_request', 'change_request_again'))
            )

            if test_case == 'change_request_again':
                # check previous change request is soft deleted
                previous_change_request = await conn.fetchrow(
                    """
                    select  o.order_status
                    ,       o.order_state
                    ,       o.is_on_change_mode
                    ,       o.is_deleted
                    from    "order" o
                    where   o.booking_id = $1;
                    """,
                    origin_id,
                )
                assert previous_change_request
                assert (
                    previous_change_request['order_status']
                    == BookingStatusTypes.CANCELLED.value
                )
                assert (
                    previous_change_request['order_state']
                    == OrderStateTypes.CLOSED_BY_CUSTOMER.value
                )
                assert not previous_change_request['is_on_change_mode']
                assert previous_change_request['is_deleted']


@pytest.mark.asyncio
class TestSpecificOrderByBookingId:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on o.booking_id = b.booking_id
            join    order_item oi on o.order_id = oi.order_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    venue v on org.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id and b.space_id = s.space_id
            limit   1;
            """
        )
        assert booking_id
        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @pytest.mark.parametrize(
        'is_fake_booking,expected_error',
        [
            # Valid booking ID (booking with existing order)
            (False, not_raises(NotFoundError)),
            # Invalid booking ID (doesn't exist in DB)
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_order_by_booking_id(
        self, db_protocol_rollback, is_fake_booking, expected_error
    ):
        conn = db_protocol_rollback.connection

        store = SpecificOrderByBookingId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        booking_id_protocol = (
            ExtractedBookingIdProtocol(booking_id=999999)
            if is_fake_booking
            else await self._get_extracted_booking_id_protocol(conn)
        )

        store.input(booking_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, OrderProtocol)
            assert result.order


@pytest.mark.asyncio
class TestSpecificOrderByOrderId:
    @staticmethod
    async def _get_extracted_order_id_protocol(conn, is_fake_order_id):
        if is_fake_order_id:
            order_id = 999999
        else:
            order_id = await conn.fetchval(
                """
                select  o.order_id
                from    "order" o
                join    booking b on o.booking_id = b.booking_id
                join    organisation org on b.organisation_id = org.organisation_id
                join    venue v on org.organisation_id = v.organisation_id
                join    "space" s on s.venue_id = v.venue_id and s.space_id = b.space_id
                where   o.order_state is not null
                order by random()
                limit    1;
                """
            )
            assert order_id
        return ExtractedOrderIdProtocol(order_id=order_id)

    @pytest.mark.parametrize(
        'is_fake_order_id,expected_error',
        [
            # Valid order ID
            (False, not_raises(Exception)),
            # Invalid order ID
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_order_by_order_id(
        self,
        db_protocol_rollback,  # conftest fixture
        is_fake_order_id,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificOrderByOrderId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_order_id_protocol = (
            await self._get_extracted_order_id_protocol(conn, is_fake_order_id)
        )
        order_id = extracted_order_id_protocol.order_id
        store.input(extracted_order_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, OrderProtocol)
            assert result.order
            assert result.order.order_id == order_id


@pytest.mark.asyncio
class TestUpdatedOrderStatus:
    @staticmethod
    async def _get_order(conn, test_case):
        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            join    booking b on b.booking_id = o.booking_id
            where   b.booking_status = 'PENDING'::bookingstatuses
            and     o.order_status = 'PENDING'::orderstatuses
            and     b.booking_type = 'DIRECT'::bookingtypes
            and     o.order_state = 'PAYMENT_PENDING'::orderstates
            order by random()
            limit   1;
            """
        )
        assert order

        if test_case == 'passed_post_payment_booking_updated':
            await conn.execute(
                """
                update  booking b
                set     booking_status = 'PASSED'::bookingstatuses
                ,       is_afterpay_requested = true
                where   b.booking_id = $1;
                """,
                order['booking_id'],
            )
            await conn.execute(
                """
                update  "order" o
                set     order_status = 'PASSED'::orderstatuses
                where   o.booking_id = $1;
                """,
                order['booking_id'],
            )
        return order

    @staticmethod
    def _get_payment_to_order_status_protocol(payment_status):
        mapped_values = PAYMENT_TO_ORDER_STATUSES.get(payment_status)
        return PaymentToOrderStatusProtocol(
            payment_status=payment_status,
            order_status=mapped_values[0],
            order_state=mapped_values[1],
        )

    @staticmethod
    def _get_payment_info_protocol(payment_status, pending_order_record):
        order_id = pending_order_record.get('order_id')
        return PaymentInfoProtocol(
            order_id=order_id,
            booking_id=order_id,
            payment_status=payment_status,
            total_paid=100.0,
            is_refund=False,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'classic_paid_order',
            'passed_post_payment_booking_updated',
            'no_order_status_specified',
        ],
    )
    async def test_updated_order_status(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = UpdatedOrderStatus()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        # get pending for payment order
        order = await self._get_order(conn, test_case)

        payment_info_protocol = PaymentInfoProtocol(
            payment_status='paid',
            order_id=order['order_id'],
            booking_id=order['booking_id'],
            total_paid=100,
            is_refund=False,
        )
        store.input(payment_info_protocol)
        assert not store.is_active()

        payment_to_booking_status_protocol = PaymentToOrderStatusProtocol(
            payment_status='paid',
            order_status=None
            if test_case == 'no_order_status_specified'
            else OrderStatusTypes.PAID,
            order_state=None
            if test_case == 'no_order_status_specified'
            else OrderStateTypes.PAID,
        )
        store.input(payment_to_booking_status_protocol)
        assert store.is_active()

        result = await store.output()

        assert isinstance(result, OrderProtocol)
        assert result.order.order_id == order['order_id']

        if test_case == 'classic_paid_order':
            assert result.order.order_status == OrderStatusTypes.PAID
            assert result.order.order_state == OrderStateTypes.PAID
            assert result.order.total_paid
        elif test_case == 'passed_post_payment_booking_updated':
            assert result.order.order_status == OrderStatusTypes.PASSED
            assert result.order.order_state == OrderStateTypes.PAID
            assert result.order.total_paid
        else:
            assert result.order.order_status == OrderStatusTypes.PENDING
            assert result.order.order_state == OrderStateTypes.PAYMENT_PENDING
            assert not result.order.total_paid
