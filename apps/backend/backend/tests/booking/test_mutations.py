"""
backend.tests.booking.test_mutations
"""

import datetime

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.booking.validators.protocols import RefundBookingProtocol
from backend.apps.booking.validators.refunded_booking import RefundBooking
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.apps.order_item.types import OrderItemTypes
from backend.tests.calendar_client_mock import MockedClient
from backend.tests.conftest import not_raises, truncate_table


@pytest.mark.asyncio
class TestUpdateBooking(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/update_booking.gql'

    @staticmethod
    async def _get_booking_id(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            booking_id = await conn.fetchval(
                """
                select      b.booking_id
                from        booking b
                join        "order" o on b.booking_id = o.booking_id
                join        order_item oi on o.order_id = oi.order_id
                join        "space" s on b.space_id = s.space_id
                join        venue v on s.venue_id = v.venue_id
                where       b.is_visible is true
                order by    random()
                limit       1;
                """
            )
        assert booking_id is not None
        return booking_id

    @pytest.mark.parametrize(
        'is_booking_invalid,variables,expected_error,is_extended,is_duplicated,is_on_dispute',
        [
            (
                # valid booking_id
                False,
                {'input': {'is_visible': True}},
                not_raises(TypeError),
                False,
                False,
                False,
            ),
            (
                # Invalid booking_id
                True,
                {'input': {'is_visible': True}},
                pytest.raises(TypeError),
                False,
                False,
                False,
            ),
            (
                # Extend payment time
                False,
                {'input': {'extend_reservation': True}},
                not_raises(TypeError),
                True,
                False,
                False,
            ),
        ],
    )
    async def test_booking_update(
        self,
        is_booking_invalid,
        variables,
        expected_error,
        is_extended,
        is_duplicated,
        is_on_dispute,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        if is_booking_invalid:
            booking_id = 999999
        else:
            booking_id = await self._get_booking_id(db_connected_protocol)

        # set request account
        account = account_protocol.account
        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req

        variables['booking_id'] = booking_id

        with expected_error:
            async with db_connected_protocol.connection.acquire() as conn:
                # set `is_reservation_extended` flag to True for duplication test
                if is_duplicated:
                    await conn.execute(
                        """
                        update booking set is_reservation_extended = true where booking_id = $1;
                        """,
                        booking_id,
                    )

            result = await ttftt_engine.execute(
                self._read_gql(),
                variables=variables,
                context=ttftt_engine_context,
            )

            assert result['data']['update_booking']
            booking = result['data']['update_booking']

            assert booking['booking_id'] == booking_id

    @pytest.mark.parametrize(
        'is_fake_booking,variables,expected_error,expect_equal',
        [
            # Set visibility to False
            (
                False,
                {'input': {'is_visible': False}},
                not_raises(TypeError),
                False,
            ),
            # Visibility is not changed (was True and is set to True)
            (
                False,
                {'input': {'is_visible': True}},
                not_raises(TypeError),
                True,
            ),
            # Invalid ID
            (
                True,
                {'input': {'is_visible': True}},
                pytest.raises(TypeError),
                True,
            ),
        ],
    )
    async def test_booking_update_set_visibility(
        self,
        is_fake_booking,
        variables,
        expected_error,
        expect_equal,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        with expected_error:
            booking_id = (
                999999
                if is_fake_booking
                else await self._get_booking_id(db_connected_protocol)
            )

            # set request account
            account = account_protocol.account
            req = ttftt_engine_context['req']
            req['account'] = account
            ttftt_engine_context['req'] = req

            variables['booking_id'] = booking_id

            async with db_connected_protocol.connection.acquire() as conn:
                # check the visibility before the update
                old_is_visible = await conn.fetchval(
                    """
                    select is_visible from booking where booking_id = $1;
                    """,
                    booking_id,
                )

            result = await ttftt_engine.execute(
                self._read_gql(),
                variables=variables,
                context=ttftt_engine_context,
            )

            assert result['data']['update_booking']['booking_id'] == booking_id

            # check the is_visible flag has been changed
            assert (
                result['data']['update_booking']['is_visible']
                == old_is_visible
            ) == expect_equal


@pytest.mark.asyncio
class TestUpdateBookingMeeting(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/update_booking_meeting.gql'

    @staticmethod
    async def _get_booking_id(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            booking_id = await conn.fetchval(
                """
                select      b.booking_id
                from        booking b
                join        "order" o on b.booking_id = o.booking_id
                join        order_item oi on o.order_id = oi.order_id
                join        "space" s on b.space_id = s.space_id
                where       b.booking_status = 'PENDING'
                and         b.slot_start is not null
                order by    random()
                limit       1;
                """
            )
        assert booking_id is not None
        return booking_id

    @pytest.mark.parametrize(
        'is_fake_booking,variables,expected_error,expected_status,expected_name',
        [
            # Set meeting name
            (
                False,
                {'input': {'meeting_name': 'Blah-blah'}},
                not_raises(TypeError),
                'PENDING',
                'Blah-blah',
            ),
            (
                True,
                {'input': {'meeting_name': 'Blah-blah'}},
                pytest.raises(TypeError),
                'PENDING',
                'Blah-blah',
            ),
        ],
    )
    async def test_booking_update_meeting(
        self,
        is_fake_booking,
        variables,
        expected_error,
        expected_status,
        expected_name,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        account_protocol,  # conftest fixture
        monkeypatch,
    ):
        with expected_error:
            booking_id = (
                999999
                if is_fake_booking
                else await self._get_booking_id(db_connected_protocol)
            )

            # set request account
            account = account_protocol.account
            req = ttftt_engine_context['req']
            req['account'] = account
            ttftt_engine_context['req'] = req

            variables['booking_id'] = booking_id
            variables['input']['is_afterpay_requested'] = False

            monkeypatch.setattr(
                'backend.apps.calendar.stores.calendar_client.Client',
                MockedClient,
            )

            result = await ttftt_engine.execute(
                self._read_gql(),
                variables=variables,
                context=ttftt_engine_context,
            )

            assert (
                result['data']['update_booking_meeting']['booking_id']
                == booking_id
            )

            # check the booking status and name
            assert (
                result['data']['update_booking_meeting']['meeting_name']
                == expected_name
            )
            assert (
                result['data']['update_booking_meeting']['booking_status']
                == expected_status
            )
            assert not result['data']['update_booking_meeting'][
                'is_afterpay_requested'
            ]


@pytest.mark.asyncio
class TestBookingApproving(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/approve_booking_request.gql'

    @staticmethod
    async def _get_booking_id(conn):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    invoice i on o.order_id = i.order_id and i.invoice_type = 'PROOF_OF_PAYMENT'::invoicetypes
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            join    organisation org on v.organisation_id = org.organisation_id
            where   b.booking_status = 'PENDING' and b.booking_type = 'REQUEST'
            order by random()
            limit   1;
            """
        )
        assert booking_id
        return booking_id

    @staticmethod
    async def _get_vendor_account(conn, booking_id):
        account = await conn.fetchrow(
            """
            select  a.*, o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    booking b on o.organisation_id = b.organisation_id
            join    "role" r on aor.role_id = r.role_id
            where   b.booking_id = $1 and r.role_type = 'OWNER'::roletype
            limit   1;
            """,
            booking_id,
        )
        assert account
        return AccountModel(**account)

    async def test_booking_approving(
        self,
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        monkeypatch,  # pytest fixture
    ):
        conn = db_protocol_rollback.connection

        req = ttftt_engine_context['req']
        booking_id = await self._get_booking_id(conn)
        vendor_account = await self._get_vendor_account(conn, booking_id)

        req['account'] = vendor_account
        ttftt_engine_context['req'] = req

        monkeypatch.setattr(
            'backend.apps.calendar.stores.calendar_client.Client', MockedClient
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'booking_id': booking_id},
        )
        assert result['data']['booking_approve']
        assert result['data']['booking_approve']['booking_id'] == booking_id


BOOKING_START = datetime.datetime.now() + datetime.timedelta(days=5)
BOOKING_END = BOOKING_START + datetime.timedelta(hours=4)


@pytest.mark.asyncio
class TestGetBookingPreliminaryCalculation(GQLReadingMixin):
    GQL_FILE_PATH = (
        'tests/booking/queries/get_booking_preliminary_calculation.gql'
    )

    @pytest.mark.parametrize('has_coupon', [False, True])
    async def test_get_booking_preliminary_calculation(
        self,
        db_connected_protocol,
        ttftt_engine,
        ttftt_engine_context,
        has_coupon,
    ):
        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req

        coupon_id = None
        # get space, configuration and service IDs
        async with db_connected_protocol.connection.acquire() as conn:
            # get space ID, configuration ID and system service ID
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    space_configuration sc on s.space_id = sc.space_id
                join    venue v on s.venue_id = v.venue_id
                join    venue_service vs on v.venue_id = vs.venue_id
                join    system_service ss on vs.system_service_id = ss.system_service_id
                join    organisation o on v.organisation_id = o.organisation_id
                where   s.discount_percentage > 0
                order by random()
                limit   1;
                """
            )
            assert space_id
            configuration_id = await conn.fetchval(
                """
                select  sc.configuration_id
                from    space_configuration sc
                where   sc.space_id = $1
                order by random()
                limit   1;
                """,
                space_id,
            )
            assert configuration_id
            service_id = await conn.fetchval(
                """
                select  vs.system_service_id
                from    venue_service vs
                join    system_service ss on vs.system_service_id = ss.system_service_id
                join    venue v on vs.venue_id = v.venue_id
                join    "space" s on v.venue_id = s.venue_id
                where   s.space_id = $1
                order by random()
                limit   1;
                """,
                space_id,
            )
            assert service_id

            if has_coupon:
                # insert coupon
                coupon_id = await conn.fetchval(
                    """
                    insert into coupon(space_id, coupon_code, starts_from, discount_percentage)
                    select  s.space_id
                    ,       'test'
                    ,       now()
                    ,       10
                    from    "space" s
                    where   s.space_id = $1
                    returning coupon_id;
                    """,
                    space_id,
                )
                assert coupon_id

        variables = {
            'input': {
                'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
                'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
                'is_discount_requested': False,
                'order_items': [
                    {
                        'order_item_type': OrderItemTypes.SPACE.value,
                        'reference_id': space_id,
                        'quantity': 1,
                    },
                    {
                        'order_item_type': OrderItemTypes.CONFIGURATION.value,
                        'reference_id': configuration_id,
                        'quantity': 1,
                    },
                    {
                        'order_item_type': OrderItemTypes.SERVICE.value,
                        'reference_id': service_id,
                        'quantity': 1,
                    },
                ],
                'coupon_id': coupon_id,
            }
        }

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )
        assert result['data']['get_booking_preliminary_calculation']

        async with db_connected_protocol.connection.acquire() as conn:
            if has_coupon:
                # delete coupon
                await conn.execute(
                    """
                    delete from coupon
                    where coupon_id = $1;
                    """,
                    coupon_id,
                )


@pytest.mark.asyncio
class TestBookingCancellingMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/cancel_booking.gql'

    @staticmethod
    async def get_organisation_rating(conn, booking_id):
        return await conn.fetchval(
            """
            select  orr.score
            from    organisation_reliability_rating orr
            join    organisation o on orr.organisation_id = o.organisation_id
            join    booking b on o.organisation_id = b.organisation_id
            where   b.booking_id = $1;
            """,
            booking_id,
        )

    @staticmethod
    async def _get_vendor_and_booking_id(conn):
        vendor_and_booking_id = await conn.fetchrow(
            """
            select  a.*, b.booking_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation org on aor.organisation_id = org.organisation_id
            join    booking b on b.organisation_id = org.organisation_id
            join    "order" o on b.booking_id = o.booking_id
            where   booking_status = 'PENDING'::bookingstatuses
            and     booking_type != 'OFFER'
            order by random()
            limit    1;
            """
        )
        assert vendor_and_booking_id
        booking_id = vendor_and_booking_id['booking_id']
        assert booking_id
        return AccountModel(**vendor_and_booking_id), booking_id

    @staticmethod
    async def _mocked_refunded_output(*args, **kwargs):
        return RefundBookingProtocol(
            is_refund_finished=True,
            refund_id='6q5iwyrkfzm',
            refunded_total=10.0,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'normal_booking_cancelled',
            'change_request_cancelled',
        ],
    )
    async def test_booking_canceling_mutation(
        self,
        db_protocol_rollback,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        monkeypatch,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # no real Mollie API call
        monkeypatch.setattr(
            RefundBooking, 'output', self._mocked_refunded_output
        )

        vendor, booking_id = await self._get_vendor_and_booking_id(conn)

        req = ttftt_engine_context['req']
        req['account'] = vendor
        ttftt_engine_context['req'] = req

        monkeypatch.setattr(
            'backend.apps.calendar.stores.calendar_client.Client', MockedClient
        )

        initial_organisation_rating = await self.get_organisation_rating(
            conn, booking_id
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'booking_id': booking_id,
                'cancellation_reason': 'Some reason',
                'only_updates': test_case == 'change_request_cancelled',
            },
        )
        assert result['data']['booking_cancelling']
        assert result['data']['booking_cancelling']['booking_id']
        assert result['data']['booking_cancelling']['cancellation_reason']

        is_booking_deleted = await conn.fetchval(
            """
            select  is_deleted
            from    booking
            where   booking_id = $1;
            """,
            booking_id,
        )
        assert is_booking_deleted == (test_case == 'change_request_cancelled')

        assert (
            await self.get_organisation_rating(conn, booking_id)
            == initial_organisation_rating
        )


@pytest.mark.asyncio
class TestSubmitFreeBookingMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/submit_free_booking.gql'

    @staticmethod
    async def _get_user_and_booking_id(conn):
        user_and_booking_id = await conn.fetchrow(
            """
            select  a.*, b.booking_id
            from    booking b
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account a on rba.account_id = a.account_id
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on o.order_id = oi.order_id
            where   booking_status = 'PENDING'::bookingstatuses
            and     booking_type != 'OFFER'
            and     a.account_state = 'BOOKER'::accountstates
            order by random()
            limit    1;
            """
        )
        assert user_and_booking_id
        booking_id = user_and_booking_id['booking_id']
        assert booking_id

        return AccountModel(**user_and_booking_id), booking_id

    async def test_submit_free_booking_mutation(
        self,
        db_protocol_rollback,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        user, booking_id = await self._get_user_and_booking_id(conn)

        req = ttftt_engine_context['req']
        req['account'] = user
        ttftt_engine_context['req'] = req

        # insert free coupon
        async with db_connected_protocol.connection.acquire() as _conn:
            await truncate_table(_conn, 'task_queue')

            coupon = await _conn.fetchrow(
                """
                insert into coupon(space_id, coupon_code, starts_from, discount_percentage, is_active)
                select  s.space_id
                ,       'FREE'
                ,       now() - interval '1 day'
                ,       100
                ,       true
                from    booking b
                join    "space" s on b.space_id = s.space_id
                where   b.booking_id = $1
                limit   1
                returning *;
                """,
                booking_id,
            )
            assert coupon

            await _conn.execute(
                """
                update  booking b
                set     booking_meta = jsonb_build_object(
                            'venue_working_time', '{}'::int[],
                            'coupon', jsonb_build_object(
                                'coupon_id', 1,
                                'account_id', 1,
                                'coupon_code', 'FREE',
                                'starts_from', now(),
                                'usage_limit', 1,
                                'times_applied', 0,
                                'times_used', 0,
                                'is_active', true,
                                'is_multi_use', false,
                                'ts_created', now(),
                                'discount_percentage', 100
                            )
                        )
                where  b.booking_id = $1;
                """,
                booking_id,
            )
            await _conn.execute(
                """
                update  "order" o
                set     order_total = 0
                where   o.booking_id = $1;
                """,
                booking_id,
            )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'booking_id': booking_id,
            },
        )

        assert result['data']['submit_free_booking']
        assert result['data']['submit_free_booking']['booking_id']
        assert (
            result['data']['submit_free_booking']['booking_status']
            == BookingStatusTypes.PAID.value
        )

        # check task_queue record for invoicing is inserted
        task_queue = await conn.fetchrow(
            """
            select  *
            from    task_queue
            where   event_name = 'proof_of_payment'
            """
        )
        assert task_queue
        assert (
            task_queue['payload']['order']['booking']['booking_id']
            == booking_id
        )

        # check task_queue record for booking confirmation is inserted
        task_queue = await conn.fetchrow(
            """
            select  *
            from    task_queue
            where   event_name = 'order_paid'
            """
        )
        assert task_queue
        assert task_queue['payload']['booking']['booking_id'] == booking_id
        assert task_queue['payload']['booking']['is_free']


@pytest.mark.asyncio
class TestBookingDeclineByVendorMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/decline_booking_request.gql'

    @staticmethod
    async def get_organisation_rating(conn, booking_id):
        return await conn.fetchval(
            """
            select  orr.score
            from    organisation_reliability_rating orr
            join    organisation o on orr.organisation_id = o.organisation_id
            join    booking b on o.organisation_id = b.organisation_id
            where   b.booking_id = $1;
            """,
            booking_id,
        )

    @staticmethod
    async def _get_vendor_id_with_booking(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            vendor = await conn.fetchrow(
                """
                select  a.*, aor.organisation_id, b.booking_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    booking b on b.organisation_id = aor.organisation_id
                join    "space" s on b.space_id = s.space_id
                join    venue v on s.venue_id = v.venue_id
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on b.booking_id = oi.booking_id
                where   b.booking_status != 'DECLINED'::bookingstatuses
                and     o.order_status != 'DECLINED'::orderstatuses
                and     oi.order_item_status != 'DECLINED'::orderitemstatuses
                and     b.is_deleted is false
                order by random()
                limit    1;
                """
            )
            assert vendor
            vendor_id = vendor['account_id']
            assert vendor_id
            organisation_id = vendor['organisation_id']
            assert organisation_id
            booking_id = vendor['booking_id']
            assert booking_id

            booking = await conn.fetchrow(
                """
                with _updated_booking as (
                    update  booking b
                    set     booking_status = 'PENDING'
                    ,       booking_type = 'REQUEST'
                    where   b.booking_id = $1
                    returning b.booking_id, b.booking_type, b.booking_status
                ),
                updated_order_item as (
                    update  order_item oi
                    set     order_item_status = 'PENDING'::orderitemstatuses
                    where   oi.booking_id = $1
                )
                update  "order" o
                set     order_status = 'PENDING'
                ,       order_state = 'HOST_APPROVAL'
                ,       ts_host_approval_dl = now() + interval '1 day'
                from    _updated_booking b
                where   o.booking_id = b.booking_id and o.booking_id = $1
                returning b.booking_id, b.booking_type, b.booking_status;
                """,
                booking_id,
            )
        assert booking
        booking_id = booking.get('booking_id')
        assert booking_id
        booking_type = booking.get('booking_type')
        assert booking_type == 'REQUEST'
        booking_status = booking.get('booking_status')
        assert booking_status == 'PENDING'
        return vendor, booking_id

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking', not_raises(Exception)),
            (
                'valid_booking_with_opted_out_as_prospect',
                not_raises(Exception),
            ),
            ('invalid_booking', pytest.raises(TypeError)),
        ],
    )
    async def test_booking_decline_by_vendor_mutation(
        self,
        db_protocol_rollback,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        test_case,
        expected_error,
        monkeypatch,  # pytest fixture
    ):
        conn = db_protocol_rollback.connection

        req = ttftt_engine_context['req']
        vendor, booking_id = await self._get_vendor_id_with_booking(
            db_connected_protocol
        )

        if test_case == 'invalid_booking':
            booking_id = 999999
        account = AccountModel(**vendor)
        account.account_state = UserRoleStates.VENDOR

        req['account'] = account
        ttftt_engine_context['req'] = req

        monkeypatch.setattr(
            'backend.apps.calendar.stores.calendar_client.Client', MockedClient
        )
        mutation_variables = {
            'booking_id': booking_id,
            'reason': 'Some reason',
        }

        if test_case == 'valid_booking_with_opted_out_as_prospect':
            mutation_variables['opted_out_as_prospect'] = True

        initial_organisation_rating = await self.get_organisation_rating(
            conn, booking_id
        )

        with expected_error:
            result = await ttftt_engine.execute(
                self._read_gql(),
                context=ttftt_engine_context,
                variables=mutation_variables,
            )
            assert result['data']['booking_decline_by_vendor']
            assert (
                result['data']['booking_decline_by_vendor']['booking_id']
                == booking_id
            )
            assert (
                result['data']['booking_decline_by_vendor']['booking_status']
                == BookingStatusTypes.DECLINED.value
            )
            assert result['data']['booking_decline_by_vendor'][
                'cancellation_reason'
            ]

            assert (
                await self.get_organisation_rating(conn, booking_id)
                == initial_organisation_rating
            )
