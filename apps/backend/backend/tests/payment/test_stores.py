"""
backend.tests.payment.test_stores
"""

import enum
from datetime import datetime
from datetime import timedelta

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.booking.types import BookingTypes
from backend.apps.event.types import EventNames
from backend.apps.order.models import OrderModel
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.payment.extractors.protocols import (
    ExtractedPaymentFieldsProtocol,
    ExtractedPaymentTokenProtocol,
)
from backend.apps.payment.stores.created_payment_link import (
    CreatedPaymentLink,
    RecreatedPaymentLink,
)
from backend.apps.payment.stores.payment_service import PaymentService
from backend.apps.payment.stores.protocols import (
    PaymentLinkProtocol,
    PaymentServiceProtocol,
)
from backend.apps.payment.stores.updated_payment_deadline import (
    UpdatedPaymentDeadline,
)
from backend.apps.payment.stores.protocols import (
    UpdatedPaymentDeadlineProtocol,
)
from backend.apps.payment.stores.payment_info import PaymentInfo
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.apps.payment.mappings.payment_to_order_item_status import (
    PAYMENT_TO_ORDER_ITEM_STATUSES,
)
from backend.apps.payment.mappings.payment_to_booking_status import (
    PAYMENT_TO_BOOKING_STATUSES,
)
from backend.apps.payment.mappings.payment_to_order_status import (
    PaymentToOrderStatus,
)
from backend.apps.payment.mappings.protocols import (
    PaymentToOrderStatusProtocol,
)
from backend.apps.payment.mappings.payment_to_order_item_status import (
    PaymentToOrderItemStatus,
)
from backend.apps.payment.mappings.protocols import (
    PaymentToOrderItemStatusProtocol,
)
from backend.apps.payment.mappings.payment_to_booking_status import (
    PaymentToBookingStatus,
)
from backend.apps.payment.mappings.protocols import (
    PaymentToBookingStatusProtocol,
)
from backend.apps.payment.validators.models import PaymentFields
from backend.main import settings
from backend.tests.conftest import (
    not_raises,
    TEST_MOLLIE_API_KEY,
    CHECKOUT_URL,
    PAYMENT_ID,
)
from backend.utils.exceptions import (
    NotFoundError,
    FailedServiceCallError,
)


LINK = 'https://www.mollie.com/payscreen/select-method/7UhSN1zuXS'
REDIRECT_URL = 'https://asq.global/'


# Stores tests
class CreatedPaymentLinkTestCase(enum.Enum):
    NEW_ORDER_WITHOUT_LINK = enum.auto()
    ORDER_WITH_EXISTING_LINK = enum.auto()
    PAYMENT_LINK_SHARED = enum.auto()
    WEBHOOK_STATUS_CANCELLED = enum.auto()
    WEBHOOK_STATUS_NOT_CANCELLED = enum.auto()
    PAYER_IS_VENDOR = enum.auto()
    EXTRA_PAYMENT = enum.auto()


@pytest.mark.asyncio
class TestCreatedPaymentLink:
    @staticmethod
    def _get_extracted_payment_fields_protocol():
        return ExtractedPaymentFieldsProtocol(
            payment_fields=PaymentFields.model_validate(
                {'booking_id': 1, 'redirect_url': REDIRECT_URL}
            )
        )

    @staticmethod
    async def _create_payer(conn, order_id):
        await conn.execute(
            """
            insert into rel_booking_account(account_id, booking_id, relation_type)
            select  a.account_id
            ,       $1
            ,       'payer'::bookingaccountrelationtypes
            from    account a
            left join rel_booking_account rba on a.account_id = rba.account_id
            where   rba.account_id is null
            order by random()
            limit   1;
            """,
            order_id,
        )

    @staticmethod
    async def _get_specific_order_protocol(conn, test_case):
        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account a on rba.account_id = a.account_id
            join    "space" s on b.space_id = s.space_id
            where   o.order_status = 'PENDING'::orderstatuses
            and     o.order_state is not null
            and     o.payment_link is null
            and     s.is_afterpay_allowed is false
            and     b.is_afterpay_requested = false
            and     o.order_total > 0
            order by random()
            limit   1;
            """
        )
        order = dict(order)

        if test_case == CreatedPaymentLinkTestCase.ORDER_WITH_EXISTING_LINK:
            order['payment_link'] = LINK
        elif test_case == CreatedPaymentLinkTestCase.EXTRA_PAYMENT:
            original_booking = await conn.fetchrow(
                """
                select  b.booking_id
                ,       o.order_total
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                where   b.booking_status = 'PAID'::bookingstatuses
                and     o.order_state = 'PAID'::orderstates
                and     o.order_total < $1
                and     b.booking_id != $2
                """,
                order['order_total'],
                order['booking_id'],
            )
            assert original_booking
            await conn.execute(
                """
                update  booking b
                set     origin_id = $1
                where   b.booking_id = $2;
                """,
                original_booking['booking_id'],
                order['booking_id'],
            )

        return OrderProtocol(order=OrderModel.model_validate(order))

    @staticmethod
    async def _get_vendor_account(conn):
        vendor = await conn.fetchrow(
            """
            select  a.*, o.organisation_id, r.role_type
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    "role" r on aor.role_id = r.role_id
            where   r.role_type = 'OWNER'::roletype
            and     a.account_state = 'VENDOR'::accountstates
            order   by random()
            limit   1;
            """
        )
        assert vendor
        return AccountModel(**vendor)

    @pytest.mark.parametrize(
        'test_case',
        [
            CreatedPaymentLinkTestCase.NEW_ORDER_WITHOUT_LINK,
            CreatedPaymentLinkTestCase.ORDER_WITH_EXISTING_LINK,
            CreatedPaymentLinkTestCase.PAYMENT_LINK_SHARED,
            CreatedPaymentLinkTestCase.PAYER_IS_VENDOR,
            CreatedPaymentLinkTestCase.EXTRA_PAYMENT,
        ],
    )
    async def test_created_payment_link(
        self,
        test_case,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        mocked_mollie_client,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        account_protocol.account.account_state = UserRoleStates.BOOKER
        mocked_aiohttp_request['account'] = (
            account_protocol.account
            if test_case != CreatedPaymentLinkTestCase.PAYMENT_LINK_SHARED
            else None
        )
        if test_case == CreatedPaymentLinkTestCase.PAYER_IS_VENDOR:
            mocked_aiohttp_request['account'] = await self._get_vendor_account(
                conn
            )

        store = CreatedPaymentLink(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        payment_service_protocol = PaymentServiceProtocol(
            client=mocked_mollie_client
        )
        store.input(payment_service_protocol)
        assert not store.is_active()

        specific_order_protocol = await self._get_specific_order_protocol(
            conn, test_case
        )
        store.input(specific_order_protocol)
        assert not store.is_active()
        order_id = specific_order_protocol.order.order_id

        if test_case == CreatedPaymentLinkTestCase.PAYMENT_LINK_SHARED:
            await self._create_payer(conn, order_id)

        extracted_payment_fields_protocol = (
            self._get_extracted_payment_fields_protocol()
        )
        store.input(extracted_payment_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, PaymentLinkProtocol)
        assert result.is_created
        assert result.link == CHECKOUT_URL
        assert result.payment_id == PAYMENT_ID

        if test_case == CreatedPaymentLinkTestCase.PAYMENT_LINK_SHARED:
            # check email token is saved to Redis
            cache = mocked_aiohttp_request.app['redis']
            keys = await cache.keys()
            assert len(keys) == 1
            assert 'email_token' in str(keys[0])

            # check redirect URL has email token
            assert 'email_token' in result.redirect_url
            assert 'redirect_url' in result.redirect_url
        elif test_case == CreatedPaymentLinkTestCase.PAYER_IS_VENDOR:
            assert 'afterpay=true' in result.redirect_url
        else:
            assert 'email_token' not in result.redirect_url
            assert 'redirect_url' not in result.redirect_url
            assert 'afterpay=false' in result.redirect_url

        if test_case == CreatedPaymentLinkTestCase.PAYER_IS_VENDOR:
            assert (
                result.amount
                == specific_order_protocol.order.service_fee_total
            )
        elif test_case == CreatedPaymentLinkTestCase.EXTRA_PAYMENT:
            original_total = await conn.fetchval(
                """
                select  o.order_total
                from    "order" o
                join    booking b on o.booking_id = b.booking_id
                where   b.booking_id = get_original_booking_id($1);
                """,
                order_id,
            )
            assert original_total
            assert result.amount == round(
                specific_order_protocol.order.order_total
                - float(original_total),
                2,
            )
        else:
            assert result.amount == specific_order_protocol.order.order_total


@pytest.mark.asyncio
class TestRecreatedPaymentLink:
    @staticmethod
    def _get_payment_info_protocol(test_case, order_id):
        payment_status = (
            'canceled'
            if test_case == CreatedPaymentLinkTestCase.WEBHOOK_STATUS_CANCELLED
            else 'paid'
        )
        return PaymentInfoProtocol(
            payment_status=payment_status,
            order_id=order_id,
            booking_id=order_id,
            total_paid=100.00,
        )

    @pytest.mark.parametrize(
        'test_case,expected_created',
        [
            (CreatedPaymentLinkTestCase.WEBHOOK_STATUS_CANCELLED, True),
            (CreatedPaymentLinkTestCase.WEBHOOK_STATUS_NOT_CANCELLED, False),
        ],
    )
    async def test_recreated_payment_link(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_mollie_client,  # conftest fixture
        test_case,
        expected_created,
    ):
        conn = db_protocol_rollback.connection

        store = RecreatedPaymentLink()

        # get random order ID with payment link
        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            where   payment_link is not null
            order by random()
            limit   1;
            """
        )
        assert order

        payment_service_protocol = PaymentServiceProtocol(
            client=mocked_mollie_client
        )
        store.input(payment_service_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        payment_info_protocol = self._get_payment_info_protocol(
            test_case, order['order_id']
        )
        store.input(payment_info_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, PaymentLinkProtocol)
        assert result.is_created == expected_created

        if result.is_created:
            # get new order
            new_order = await conn.fetchrow(
                """
                select  o.*
                from    "order" o
                where   order_id = $1;
                """,
                order['order_id'],
            )
            assert new_order

            # check the payment link is updated
            assert order['ts_updated'] != new_order['ts_updated']


@pytest.mark.asyncio
class TestUpdatedPaymentDeadline:
    @staticmethod
    async def _get_specific_order_protocol_without_payment_link(
        db_connected_protocol, is_fake
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            order = await conn.fetchrow(
                """
                with _selected_random_order_id as (
                    select  o.order_id
                    from    "order" o
                    join    booking b on o.booking_id = b.booking_id
                    where   b.booking_status = 'PENDING'
                    and     o.order_subtotal is not null
                    limit   1
                )
                update  "order" o
                set     order_state = 'PAYMENT_PENDING'
                ,       order_status = 'PENDING'
                ,       ts_order_cancellation_dl = now() + interval '1 hour'
                from    _selected_random_order_id o2
                where   o2.order_id = o.order_id
                returning o.*;
                """
            )
        assert order
        order = dict(order)
        assert order.get('order_subtotal') is not None
        if is_fake:
            order['order_id'] = 999999
        return OrderProtocol(order=OrderModel.model_validate(order))

    @staticmethod
    def _get_created_payment_link_protocol():
        return PaymentLinkProtocol(
            link=LINK,
            payment_id='tr_shs8q32',
            expiration_date=datetime.now() + timedelta(hours=1),
            is_created=True,
            redirect_url='',
            amount=100.00,
        )

    @pytest.mark.parametrize(
        'is_order_fake,expected_error',
        [
            (False, not_raises(NotFoundError)),
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_output_success_link_created(
        self, db_connected_protocol, is_order_fake, expected_error
    ):
        updated_payment_deadline = UpdatedPaymentDeadline()

        created_payment_link_protocol = (
            self._get_created_payment_link_protocol()
        )
        updated_payment_deadline.input(created_payment_link_protocol)
        assert not updated_payment_deadline.is_active()

        specific_order_protocol = (
            await self._get_specific_order_protocol_without_payment_link(
                db_connected_protocol, is_order_fake
            )
        )
        updated_payment_deadline.input(specific_order_protocol)
        assert not updated_payment_deadline.is_active()

        updated_payment_deadline.input(db_connected_protocol)
        assert updated_payment_deadline.is_active()

        with expected_error:
            result = await updated_payment_deadline.output()
            assert isinstance(result, UpdatedPaymentDeadlineProtocol)
            assert result.is_updated


@pytest.mark.asyncio
class TestPaymentInfo:
    @staticmethod
    def _get_extracted_payment_token_protocol(is_invalid):
        return ExtractedPaymentTokenProtocol(
            token='Invalid payment ID' if is_invalid else PAYMENT_ID
        )

    @pytest.mark.parametrize(
        'is_token_invalid,expected_error',
        [
            (False, not_raises(FailedServiceCallError)),
            (True, pytest.raises(FailedServiceCallError)),
        ],
    )
    async def test_payment_info(
        self,
        mocked_mollie_client,  # conftest fixture
        is_token_invalid,
        expected_error,
    ):
        payment_info = PaymentInfo()

        payment_service_protocol = PaymentServiceProtocol(
            client=mocked_mollie_client
        )
        payment_info.input(payment_service_protocol)
        assert not payment_info.is_active()

        extracted_payment_token_protocol = (
            self._get_extracted_payment_token_protocol(is_token_invalid)
        )
        payment_info.input(extracted_payment_token_protocol)
        assert payment_info.is_active()

        with expected_error:
            result = await payment_info.output()
            assert isinstance(result, PaymentInfoProtocol)

            assert result.order_id == mocked_mollie_client.payments.get(
                PAYMENT_ID
            ).get('metadata', {}).get('order_id')
            assert result.booking_id == mocked_mollie_client.payments.get(
                PAYMENT_ID
            ).get('metadata', {}).get('booking_id')
            assert result.payment_status == mocked_mollie_client.payments.get(
                PAYMENT_ID
            ).get('status')


@pytest.mark.asyncio
class TestPaymentToOrderStatus:
    @staticmethod
    def _get_payment_info_protocol(payment_status):
        return PaymentInfoProtocol(
            order_id=1,
            payment_status=payment_status,
            total_paid=100.0,
            booking_id=1,
        )

    @pytest.mark.parametrize(
        'payment_status,expected_order_status,expected_order_state,expected_error',
        [
            (
                'paid',
                OrderStatusTypes.PAID,
                OrderStateTypes.PAID,
                not_raises(NotFoundError),
            ),
            (
                'open',
                OrderStatusTypes.PENDING,
                OrderStateTypes.PAYMENT_PENDING,
                not_raises(NotFoundError),
            ),
            (
                'canceled',
                OrderStatusTypes.PENDING,
                OrderStateTypes.PAYMENT_FAILED,
                not_raises(NotFoundError),
            ),
            (
                'pending',
                OrderStatusTypes.PAYMENT_PROCESSING,
                OrderStateTypes.PAYMENT_PROCESSING,
                not_raises(NotFoundError),
            ),
            (
                'failed',
                OrderStatusTypes.PENDING,
                OrderStateTypes.PAYMENT_FAILED,
                not_raises(NotFoundError),
            ),
            (
                'unknown',
                OrderStatusTypes.CANCELLED,
                OrderStateTypes.PAYMENT_FAILED,
                pytest.raises(NotFoundError),
            ),
            (
                'expired',
                OrderStatusTypes.PENDING,
                OrderStateTypes.PAYMENT_FAILED,
                not_raises(NotFoundError),
            ),
        ],
    )
    async def test_output_success(
        self,
        payment_status,
        expected_order_status,
        expected_order_state,
        expected_error,
    ):
        payment_to_order_status = PaymentToOrderStatus()

        payment_to_order_status.input(
            self._get_payment_info_protocol(payment_status)
        )
        assert payment_to_order_status.is_active()

        with expected_error:
            result = await payment_to_order_status.output()
            assert isinstance(result, PaymentToOrderStatusProtocol)
            assert result.payment_status == payment_status
            assert result.order_status == expected_order_status
            assert result.order_state == expected_order_state


@pytest.mark.asyncio
class TestPaymentToOrderItemStatus:
    @pytest.mark.parametrize(
        'is_payment_status_invalid,expected_error',
        [
            (False, not_raises(NotFoundError)),
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_payment_to_order_item_status(
        self, is_payment_status_invalid, expected_error
    ):
        payment_to_order_item_status = PaymentToOrderItemStatus()

        payment_info_protocol = PaymentInfoProtocol(
            order_id=2,
            booking_id=2,
            payment_status='' if is_payment_status_invalid else 'paid',
            total_paid=0.0 if is_payment_status_invalid else 100.0,
        )
        payment_to_order_item_status.input(payment_info_protocol)
        assert payment_to_order_item_status.is_active()

        with expected_error:
            result = await payment_to_order_item_status.output()

            assert isinstance(result, PaymentToOrderItemStatusProtocol)
            expected_payment_status = 'paid'
            expected_order_item_status = PAYMENT_TO_ORDER_ITEM_STATUSES.get(
                expected_payment_status
            )

            assert result.payment_status == expected_payment_status
            assert result.order_item_status == expected_order_item_status


@pytest.mark.asyncio
class TestPaymentToBookingStatus:
    async def test_payment_to_booking_status(self):
        payment_to_booking_status = PaymentToBookingStatus()

        payment_info_protocol = PaymentInfoProtocol(
            order_id=3,
            booking_id=3,
            payment_status='paid',
            total_paid=100.0,
        )
        payment_to_booking_status.input(payment_info_protocol)
        assert payment_to_booking_status.is_active()
        result = await payment_to_booking_status.output()

        assert isinstance(result, PaymentToBookingStatusProtocol)
        expected_payment_status = 'paid'
        expected_booking_status = PAYMENT_TO_BOOKING_STATUSES.get(
            expected_payment_status
        )

        assert result.payment_status == expected_payment_status
        assert result.booking_status == expected_booking_status


@pytest.mark.asyncio
class TestOrderPaidEmailTask:
    @pytest.mark.parametrize(
        'booking_type',
        (
            # Direct booking
            BookingTypes.DIRECT,
            # Booking request
            BookingTypes.REQUEST,
        ),
    )
    async def test_email_task_created(
        self, db_protocol_rollback, booking_type
    ):
        conn = db_protocol_rollback.connection

        # truncate task_queue table
        await conn.execute("""truncate only task_queue;""")

        # get random order
        order = await conn.fetchrow(
            """
            select  *
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            where   b.booking_type = $1::bookingtypes
            and     o.order_status != 'PAID'::orderstatuses
            order by random()
            limit   1;
            """,
            booking_type.value,
        )
        assert order

        # update order status ot PAID
        await conn.execute(
            """
            update  "order" o
            set     order_status = 'PAID'::orderstatuses
            where   o.booking_id = $1;
            """,
            order.get('booking_id'),
        )

        # check the task_queue table was populated by three records
        # one for guest and two for host
        tasks = await conn.fetch(
            """
            select * from task_queue;
            """
        )
        assert tasks
        assert len(tasks) == 3

        task_names = [task['event_name'] for task in tasks]
        task_names.sort()

        assert task_names[0] == EventNames.DIRECT_BOOKING_CREATED.value
        assert task_names[1] == EventNames.ORDER_PAID.value
        assert task_names[2] == EventNames.ORDER_PAID.value


@pytest.mark.asyncio
class TestPaymentService:
    async def test_payment_service(
        self,
        mocked_mollie_client,  # conftest fixture
        monkeypatch,  # pytest fixture
    ):
        store = PaymentService()
        assert store.is_active()

        # mock the mollie client
        monkeypatch.setattr('mollie.api.client.Client', mocked_mollie_client)

        mollie_api_key_copy = settings.MOLLIE_API_KEY
        settings.MOLLIE_API_KEY = TEST_MOLLIE_API_KEY

        result = await store.output()
        assert isinstance(result, PaymentServiceProtocol)
        assert type(result.client) == type(mocked_mollie_client)
        assert result.client.api_key == TEST_MOLLIE_API_KEY

        settings.MOLLIE_API_KEY = mollie_api_key_copy

        # call client again, the same client should be returned
        second_result = await store.output()
        assert result.client == second_result.client
