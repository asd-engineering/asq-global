"""
backend.tests.order_item.test_stores
"""

from datetime import datetime, timedelta

import pytest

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
from backend.apps.order.models import OrderModel
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order.extractors.protocols import ExtractedOrderIdProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.models import OrderItemModel
from backend.apps.order_item.stores.all_order_items import (
    AllOrderItemsByBookingId,
    AllOrderItemsByOrderId,
)
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.apps.order_item.stores.bulk_created_space_order_items import (
    BulkCreatedSpaceOrderItems,
)
from backend.apps.order_item.validators.models import OrderItemInputModel
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError
from backend.apps.order_item.stores.updated_order_item_status import (
    UpdatedOrderItemStatus,
)
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.apps.payment.mappings.protocols import (
    PaymentToOrderItemStatusProtocol,
)
from backend.apps.order_item.types import OrderItemStatuses, OrderItemTypes


BOOKING_START = datetime.now().replace(hour=10, minute=0)


@pytest.mark.asyncio
class TestAllOrderItems:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_id', not_raises(Exception)),
            ('has_mandatory_services', not_raises(Exception)),
            ('invalid_booking_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_order_items_by_booking_id(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        all_order_items = AllOrderItemsByBookingId()

        all_order_items.input(db_protocol_rollback)
        assert not all_order_items.is_active()

        if test_case == 'invalid_booking_id':
            booking_id = 999999
        else:
            # get valid booking ID for booking with order items
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                join    order_item oi on b.booking_id = oi.booking_id
                join    "order" o on b.booking_id = o.booking_id
                where   oi.order_item_type = 'SERVICE'
                order by random()
                limit   1;
                """
            )
        assert booking_id

        extracted_booking_id_protocol = ExtractedBookingIdProtocol(
            booking_id=booking_id
        )
        all_order_items.input(extracted_booking_id_protocol)
        assert all_order_items.is_active()

        if test_case == 'has_mandatory_services':
            await conn.execute(
                """
                update  venue_service vs
                set     is_mandatory = true
                from    booking b
                join    "space" s on b.space_id = s.space_id
                join    venue v on s.venue_id = v.venue_id
                join    order_item oi on b.booking_id = oi.booking_id
                where   b.booking_id = $1
                and     oi.order_item_type = 'SERVICE'
                and     vs.system_service_id = oi.reference_id
                and     vs.venue_id = v.venue_id;
                """,
                booking_id,
            )

        with expected_error:
            result = await all_order_items.output()
            assert isinstance(result, OrderItemsProtocol)
            assert bool(result.order_items) == (
                test_case != 'invalid_booking_id'
            )
            assert result.order_items[0].booking_id == booking_id

            # check the response contain service name and type for order items with `SERVICE` type
            service_order_items = [
                order_item
                for order_item in result.order_items
                if order_item.order_item_type == OrderItemTypes.SERVICE.value
            ]
            assert service_order_items

            for service in service_order_items:
                assert service.service_name
                assert service.service_type
                assert bool(service.is_mandatory) == (
                    test_case == 'has_mandatory_services'
                )

    @pytest.mark.parametrize(
        'fake_order,expected_error,has_items',
        [
            # Valid order ID
            (False, not_raises(NotFoundError), True),
            # Invalid order ID -- raise NotFoundError
            (True, pytest.raises(NotFoundError), False),
        ],
    )
    async def test_all_order_items_by_order_id(
        self, db_protocol_rollback, fake_order, expected_error, has_items
    ):
        all_order_items = AllOrderItemsByOrderId()

        all_order_items.input(db_protocol_rollback)
        assert not all_order_items.is_active()

        conn = db_protocol_rollback.connection
        # get valid order ID for order with order items
        order_id = await conn.fetchval(
            """
            select  o.order_id
            from    "order" o
            join    order_item oi using (order_id)
            limit   1;
            """
        )

        if fake_order:
            order_id = 999999

        extracted_order_id_protocol = ExtractedOrderIdProtocol(
            order_id=order_id
        )
        all_order_items.input(extracted_order_id_protocol)
        assert all_order_items.is_active()

        with expected_error:
            result = await all_order_items.output()

            assert isinstance(result, OrderItemsProtocol)
            assert bool(result.order_items) == has_items
            assert result.order_items[0].order_id == order_id


@pytest.mark.asyncio
class TestBulkCreatedSpaceOrderItems:
    @staticmethod
    async def _get_system_service_id(conn, space_id):
        system_service_id = await conn.fetchval(
            """
            select  vs.system_service_id
            from    venue_service vs
            join    venue v on vs.venue_id = v.venue_id
            join    "space" s on v.venue_id = s.venue_id
            join    system_service ss on vs.system_service_id = ss.system_service_id
            where   s.space_id = $1
            and     vs.price > 0
            limit   1;
            """,
            space_id,
        )
        assert system_service_id
        return system_service_id

    @staticmethod
    def _get_extracted_order_item_fields_protocol(
        system_service_id, space_id, configuration_id
    ):
        fields = [
            OrderItemInputModel.model_validate(
                {
                    'reference_id': space_id,
                    'quantity': 1,
                    'order_item_type': OrderItemTypes.SPACE.value,
                }
            ),
            OrderItemInputModel.model_validate(
                {
                    'reference_id': configuration_id,
                    'quantity': 1,
                    'order_item_type': OrderItemTypes.CONFIGURATION.value,
                }
            ),
            OrderItemInputModel.model_validate(
                {
                    'reference_id': system_service_id,
                    'quantity': 1,
                    'order_item_type': OrderItemTypes.SERVICE.value,
                }
            ),
        ]
        return ExtractedOrderItemFieldsProtocol(order_item_fields=fields)

    @staticmethod
    def _get_created_booking_protocol(space_id):
        record = {
            'booking_id': 7,
            'venue_id': None,
            'space_id': space_id,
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
        return BookingProtocol(booking=BookingModel.model_validate(record))

    @staticmethod
    async def _get_created_order_protocol(conn):
        order_id = await conn.fetchval(
            """
            select order_id from "order" order by random() limit 1;
            """
        )
        assert order_id

        _order_record = {
            'order_id': order_id,
            'order_status': OrderStatusTypes.PENDING,
            'order_subtotal': 100.0,
            'service_fee': 15.0,
            'vat_total': 20.0,
            'order_total_vat_excl': 120.0,
            'order_total': 140.0,
            'order_state': OrderStateTypes.PAYMENT_PENDING,
            'ts_order_cancellation_dl': datetime.now() + timedelta(days=2),
            'payment_link': 'http://aLH8gf.ZZ',
            'order_dispute_th': 24,
        }
        return OrderProtocol(order=OrderModel.model_validate(_order_record))

    @staticmethod
    def _get_extracted_booking_fields_protocol(
        space_id,
        is_pending_for_discount,
        slots_hours_timedelta=4,
    ):
        fields = {
            'space_id': space_id,
            'is_pending_for_discount': is_pending_for_discount,
            'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
            'booking_end': f'{(BOOKING_START + timedelta(hours=slots_hours_timedelta)):%Y-%m-%d %H:%M}',
            'attendees': 5,
        }
        return ExtractedBookingFieldsProtocol(
            booking_fields=BookingInputModel.model_validate(fields)
        )

    @staticmethod
    async def _get_booking_calculation_protocol(
        db_protocol_rollback,
        extracted_booking_fields_protocol,
        extracted_order_item_fields_protocol,
        mocked_aiohttp_request,
    ):
        calculation_store = BookingCalculation(request=mocked_aiohttp_request)

        calculation_store.input(extracted_booking_fields_protocol)
        calculation_store.input(extracted_order_item_fields_protocol)
        calculation_store.input(
            ExtractedBookingEditModeProtocol(booking_edit_mode=None)
        )
        calculation_store.input(db_protocol_rollback)
        calculation_store.input(ExtractedCouponIdProtocol(coupon_id=None))
        assert calculation_store.is_active()

        return await calculation_store.output()

    @pytest.mark.parametrize(
        'test_case',
        [
            'is_pending_for_discount',
            'no_discount',
            'change_request_override',
        ],
    )
    async def test_bulk_created_space_order_items(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        mocked_aiohttp_request['account'] = account_protocol.account

        # get space id for space with discount rate higher than 0
        space = await conn.fetchrow(
            """
            select      s.space_id, sc.configuration_id
            from        "space" s
            join        venue v on s.venue_id = v.venue_id
            join        venue_service vs on v.venue_id = vs.venue_id
            join        organisation o on v.organisation_id = o.organisation_id
            join        space_configuration sc on s.space_id = sc.space_id
            where       s.discount_percentage > 0
            and         sc.configuration_price > 0
            and         vs.price > 0
            order by    random()
            limit       1;
            """
        )
        assert space
        space_id = space['space_id']
        configuration_id = space['configuration_id']
        assert configuration_id

        # get valid system service
        system_service_id = await self._get_system_service_id(conn, space_id)

        store = BulkCreatedSpaceOrderItems()

        extracted_booking_fields_protocol = (
            self._get_extracted_booking_fields_protocol(
                space_id, test_case == 'is_pending_for_discount'
            )
        )
        store.input(extracted_booking_fields_protocol)
        assert not store.is_active()

        extracted_order_item_fields_protocol = (
            self._get_extracted_order_item_fields_protocol(
                system_service_id, space_id, configuration_id
            )
        )
        store.input(extracted_order_item_fields_protocol)
        assert not store.is_active()
        booking_calculation_protocol = (
            await self._get_booking_calculation_protocol(
                db_protocol_rollback,
                extracted_booking_fields_protocol,
                extracted_order_item_fields_protocol,
                mocked_aiohttp_request,
            )
        )
        store.input(booking_calculation_protocol)
        assert not store.is_active()

        created_booking_protocol = self._get_created_booking_protocol(space_id)
        store.input(created_booking_protocol)
        assert not store.is_active()

        extracted_booking_edit_mode_protocol = ExtractedBookingEditModeProtocol(
            booking_edit_mode=BookingEditModeModel.model_validate(
                {
                    'booking_id': await conn.fetchval(
                        """
                        select  b.booking_id
                        from    booking b
                        join    "order" o on b.booking_id = o.booking_id
                        join    order_item oi on b.booking_id = oi.booking_id
                        where   b.booking_status = 'PENDING'::bookingstatuses
                        order by random()
                        limit   1;
                        """
                    )
                }
            )
            if test_case == 'change_request_override'
            else None
        )
        store.input(extracted_booking_edit_mode_protocol)
        assert not store.is_active()
        origin_id = (
            extracted_booking_edit_mode_protocol.booking_edit_mode.booking_id
            if test_case == 'change_request_override'
            else None
        )

        if test_case == 'change_request_override':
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
                where   b.booking_id = $1;
                """,
                origin_id,
            )

        created_order_protocol = await self._get_created_order_protocol(conn)
        store.input(created_order_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, OrderItemsProtocol)
        assert result.order_items

        for item in result.order_items:
            # Check the discount is applied for space and configuration (if requested)
            if item.order_item_type in (
                OrderItemTypes.SPACE,
                OrderItemTypes.CONFIGURATION,
            ):
                assert item.discount_applied == (
                    test_case == 'is_pending_for_discount'
                )
                assert bool(item.discount) == (
                    test_case == 'is_pending_for_discount'
                )
            else:
                # Check the discount is not applied for services
                assert not item.discount_applied
                assert not item.discount

            assert item.order_item_price
            assert item.service_fee_rate
            assert item.service_fee
            assert item.vat_rate
            assert item.vat
            assert item.order_item_total

        if test_case == 'change_request_override':
            # check previous order items are cancelled
            previous_order_items = await conn.fetch(
                """
                select  oi.order_item_status, oi.is_deleted
                from    order_item oi
                where   oi.booking_id = $1;
                """,
                origin_id,
            )
            assert previous_order_items
            for item in previous_order_items:
                assert (
                    item['order_item_status']
                    == OrderItemStatuses.CANCELLED.value
                )
                assert item['is_deleted']


@pytest.mark.asyncio
class TestUpdatedOrderItemStatus:
    @staticmethod
    async def _get_pending_order(conn):
        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            join    order_item oi on oi.order_id = o.order_id
            join    booking b on o.booking_id = b.booking_id
            join    "space" s on b.space_id = s.space_id
            where   o.order_status = 'PENDING'
            and     o.total_paid = 0.0
            and     o.order_state is not null
            and     oi.booking_id = b.booking_id
            order   by random()
            limit   1;
            """
        )
        assert order
        return OrderProtocol(order=OrderModel(**order))

    @staticmethod
    def _get_payment_info_protocol(order_id):
        return PaymentInfoProtocol(
            order_id=order_id,
            payment_status='pending',
            total_paid=100.0,
            booking_id=order_id,
        )

    @staticmethod
    def _get_payment_to_order_item_status_protocol(test_case):
        return PaymentToOrderItemStatusProtocol(
            payment_status='paid',
            order_item_status=OrderItemStatuses.PAID
            if test_case == 'order_item_status_paid'
            else None,
        )

    @staticmethod
    async def _get_order_items(conn, order_id):
        order_items = await conn.fetch(
            """
            select  oi.*
            from    order_item as oi
            join    "order" o on o.order_id = oi.order_id
            where   o.order_id = $1;
            """,
            order_id,
        )
        assert order_items
        return OrderItemsProtocol(
            order_items=[OrderItemModel(**item) for item in order_items]
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'order_item_status_paid',
            'order_item_status_not_changed',
        ],
    )
    async def test_updated_order_item_status(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        order_protocol = await self._get_pending_order(conn)
        order_id = order_protocol.order.order_id

        store = UpdatedOrderItemStatus()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        payment_info_protocol = self._get_payment_info_protocol(order_id)
        store.input(payment_info_protocol)
        assert not store.is_active()

        payment_to_order_item_status_protocol = (
            self._get_payment_to_order_item_status_protocol(test_case)
        )
        store.input(payment_to_order_item_status_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, OrderItemsProtocol)

        order_items = await self._get_order_items(conn, order_id)
        assert len(result.order_items) == len(order_items.order_items)

        for item in result.order_items:
            assert (
                item.order_item_status == OrderItemStatuses.PAID
                if test_case == 'order_item_status_paid'
                else OrderItemStatuses.PENDING
            )
