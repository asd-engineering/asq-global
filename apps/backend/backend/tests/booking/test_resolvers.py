"""
backend.tests.booking.test_resolvers
"""

import enum

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.booking_account.types import BookingAccountRelationTypes
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


class SpecificBookingTestCase(enum.Enum):
    USER_IS_A_VALID_BOOKER = enum.auto()
    USER_IS_A_VALID_PAYER = enum.auto()
    USER_IS_A_VALID_OWNER = enum.auto()
    USER_IS_A_VALID_TEAM_MEMBER = enum.auto()
    USER_HAS_NO_RELATIONS_TO_BOOKING = enum.auto()
    INVALID_BOOKING_ID = enum.auto()
    BOOKING_IS_DELETED = enum.auto()
    HAS_ORIGIN_ID = enum.auto()


@pytest.mark.asyncio
class TestSpecificBooking(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/specific_booking.gql'

    @staticmethod
    async def _get_booking(db_connected_protocol, test_case):
        rel_type = (
            BookingAccountRelationTypes.PAYER.value
            if test_case == SpecificBookingTestCase.USER_IS_A_VALID_PAYER
            else BookingAccountRelationTypes.BOOKER.value
        )

        async with db_connected_protocol.connection.acquire() as conn:
            booking = await conn.fetchrow(
                """
                select  b.booking_id, vendor.account_id as vendor_id, org.organisation_id
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on b.booking_id = oi.booking_id
                join    rel_booking_account rba on b.booking_id = rba.booking_id
                        and rba.relation_type = $1::bookingaccountrelationtypes
                join    organisation org on b.organisation_id = org.organisation_id
                join    account_organisation_role aor on org.organisation_id = aor.organisation_id
                join    account vendor on aor.account_id = vendor.account_id
                join    account guest on rba.account_id = guest.account_id
                join    "space" s on b.space_id = s.space_id
                join    image i on i.entity_id = vendor.account_id and i.entity_type = 'ACCOUNT'::imageentitytypes
                where   o.order_state is not null
                and     guest.account_state = 'BOOKER'::accountstates
                and     vendor.account_state = 'VENDOR'::accountstates
                order by random()
                limit    1;
                """,
                rel_type,
            )

            if test_case == SpecificBookingTestCase.BOOKING_IS_DELETED:
                await conn.execute(
                    """
                    update booking set is_deleted = true where booking_id = $1;
                    """,
                    booking['booking_id'],
                )
        assert booking
        return booking

    @staticmethod
    async def _get_account(db_connected_protocol, test_case, booking_id):
        async with db_connected_protocol.connection.acquire() as conn:
            if test_case == SpecificBookingTestCase.USER_IS_A_VALID_BOOKER:
                account = await conn.fetchrow(
                    """
                    select  a.*
                    from    account a
                    join    rel_booking_account rba on a.account_id = rba.account_id
                            and rba.relation_type = 'booker'::bookingaccountrelationtypes
                    join    booking b on b.booking_id = rba.booking_id
                    where   b.booking_id = $1 and a.account_state = 'BOOKER'::accountstates
                    limit   1;
                    """,
                    booking_id,
                )
                assert account

                await conn.execute(
                    """
                    update account set account_state = 'BOOKER'::accountstates where account_id = $1;
                    """,
                    account['account_id'],
                )

                # set account avatar
                await conn.execute(
                    """
                    insert into image(entity_id, entity_type, "order", image_url)
                    select  (
                                select  a.account_id
                                from    account a
                                join    account_organisation_role aor on a.account_id = aor.account_id
                                join    organisation o on aor.organisation_id = o.organisation_id
                                join    "role" r on aor.role_id = r.role_id
                                join    booking b on b.organisation_id = o.organisation_id
                                where   b.booking_id = $1
                                and     r.role_type = 'OWNER'::roletype
                            )
                    ,       'ACCOUNT'::imageentitytypes
                    ,       0
                    ,       'https://asq.global';
                    """,
                    booking_id,
                )
            elif test_case == SpecificBookingTestCase.USER_IS_A_VALID_PAYER:
                account = await conn.fetchrow(
                    """
                    select  a.*
                    from    account a
                    join    rel_booking_account rba on a.account_id = rba.account_id
                            and rba.relation_type = 'payer'::bookingaccountrelationtypes
                    join    booking b on b.booking_id = rba.booking_id
                    where   b.booking_id = $1
                    limit   1;
                    """,
                    booking_id,
                )
            elif (
                test_case
                == SpecificBookingTestCase.USER_IS_A_VALID_TEAM_MEMBER
            ):
                organisation_id = await conn.fetchval(
                    """
                    select  organisation_id
                    from    booking
                    where   booking_id = $1;
                    """,
                    booking_id,
                )
                assert organisation_id

                inserted_account_id = await conn.fetchval(
                    """
                    insert into account_organisation_role(account_id, organisation_id, role_id)
                    values (
                        (
                            select  a.account_id
                            from    account a
                            left join account_organisation_role aor on a.account_id = aor.account_id
                            where   aor.account_id is null
                            order by random()
                            limit   1
                        ),
                        $1,
                        (select role_id from "role" where role_type = 'VENUE_MANAGER'::roletype)
                    )
                    on conflict (account_id, organisation_id, role_id)
                    do update set ts_updated = now()
                    returning account_id;
                    """,
                    organisation_id,
                )
                assert inserted_account_id

                await conn.execute(
                    """
                    update account set account_state = 'VENDOR'::accountstates where account_id = $1;
                    """,
                    inserted_account_id,
                )

                account = await conn.fetchrow(
                    """
                    select  a.*, aor.organisation_id, r.role_type
                    from    account a
                    join    account_organisation_role aor on a.account_id = aor.account_id
                    join    "role" r on aor.role_id = r.role_id
                    where   a.account_id = $1;
                    """,
                    inserted_account_id,
                )
            elif test_case == SpecificBookingTestCase.USER_IS_A_VALID_OWNER:
                account = await conn.fetchrow(
                    """
                    select  a.*
                    from    account a
                    join    account_organisation_role aor on a.account_id = aor.account_id
                    join    organisation o on aor.organisation_id = o.organisation_id
                    join    booking b on o.organisation_id = b.organisation_id
                    join    "role" r on aor.role_id = r.role_id
                    where   b.booking_id = $1
                    and     r.role_type = 'OWNER'::roletype
                    limit   1;
                    """,
                    booking_id,
                )
            else:
                account = await conn.fetchrow(
                    """
                    select  a.*
                    from    account a
                    join    rel_booking_account rba on true
                    left join account_organisation_role aor on a.account_id = aor.account_id
                    where   a.account_id != rba.account_id
                    and     aor.account_id is null
                    order by random()
                    limit   1;
                    """
                )
        assert account
        account = AccountModel(**account)
        return account

    @pytest.mark.parametrize(
        'test_case',
        [
            SpecificBookingTestCase.USER_IS_A_VALID_BOOKER,
            SpecificBookingTestCase.USER_IS_A_VALID_PAYER,
            SpecificBookingTestCase.USER_IS_A_VALID_OWNER,
            SpecificBookingTestCase.USER_IS_A_VALID_TEAM_MEMBER,
            SpecificBookingTestCase.USER_HAS_NO_RELATIONS_TO_BOOKING,
            SpecificBookingTestCase.INVALID_BOOKING_ID,
            SpecificBookingTestCase.BOOKING_IS_DELETED,
            SpecificBookingTestCase.HAS_ORIGIN_ID,
        ],
    )
    async def test_specific_booking(
        self,
        test_case,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        booking = await self._get_booking(db_connected_protocol, test_case)
        booking_id = booking.get('booking_id')
        vendor_id = booking.get('vendor_id')
        organisation_id = booking.get('organisation_id')

        if test_case == SpecificBookingTestCase.INVALID_BOOKING_ID:
            booking_id = 999999

        account = await self._get_account(
            db_connected_protocol, test_case, booking_id
        )

        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req

        if test_case == SpecificBookingTestCase.HAS_ORIGIN_ID:
            async with db_connected_protocol.connection.acquire() as conn:
                await conn.execute(
                    """
                    update  booking b
                    set     origin_id = (
                                select  b2.booking_id
                                from    booking b2
                                where   b2.booking_id != $1
                                order by random()
                                limit   1
                            )
                    where   b.booking_id = $1;
                    """,
                    booking_id,
                )

        variables = {'booking_id': booking_id}

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )

        if test_case in (
            SpecificBookingTestCase.USER_IS_A_VALID_BOOKER,
            SpecificBookingTestCase.USER_IS_A_VALID_PAYER,
            SpecificBookingTestCase.USER_IS_A_VALID_OWNER,
            SpecificBookingTestCase.USER_IS_A_VALID_TEAM_MEMBER,
        ):
            assert result['data']['specific_booking'] is not None
            assert (
                result['data']['specific_booking']['booking_id'] == booking_id
            )
            assert result['data']['specific_booking']['slot_start']
            assert result['data']['specific_booking']['slot_end']
            assert result['data']['specific_booking']['ts_created']
            assert result['data']['specific_booking']['ts_reservation_end']
            assert (
                result['data']['specific_booking']['is_afterpay_requested']
                is not None
            )
            assert result['data']['specific_booking']['order']['order_id']

            # check the order has price (at least 0.0)
            assert (
                result['data']['specific_booking']['order']['order_total']
                >= 0.0
            )

            # check the order has order_items
            assert result['data']['specific_booking']['order']['order_items']
            for service in result['data']['specific_booking']['order'][
                'order_items'
            ]:
                assert service['is_mandatory'] is not None

            # check vendor resolver
            assert result['data']['specific_booking']['order']['vendor']
            assert (
                result['data']['specific_booking']['order']['vendor'][
                    'account_id'
                ]
                == vendor_id
            )
            assert (
                result['data']['specific_booking']['order']['vendor'][
                    'organisation_id'
                ]
                == organisation_id
            )

            # check booker resolver
            assert result['data']['specific_booking']['order']['booker'][
                'account_id'
            ]
            assert bool(result['data']['specific_booking']['origin']) == (
                test_case == SpecificBookingTestCase.HAS_ORIGIN_ID
            )
        else:
            assert not result['data']['specific_booking']


@pytest.mark.asyncio
class TestUserBookings(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/user_bookings.gql'

    @staticmethod
    async def _account_with_bookings(conn):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            join    rel_booking_account rba on a.account_id = rba.account_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    booking b on rba.booking_id = b.booking_id
            join    "order" o on b.booking_id = o.booking_id
            where   b.is_visible is true
            and     b.is_on_dispute is false
            and     a.account_state = 'BOOKER'::accountstates
            and     b.booking_type <> 'OFFER'::bookingtypes;
            """
        )
        assert account
        account = AccountModel(**account)
        return account

    @staticmethod
    async def _account_without_bookings(conn):
        account = await conn.fetchrow(
            """
            select      a.*
            from        account a
            left join   rel_booking_account rba on a.account_id = rba.account_id
            where       rba.account_id is null
            limit   1;
            """
        )
        assert account is not None
        account = AccountModel(**account)
        return account

    @pytest.mark.parametrize(
        'test_case',
        ['user_with_bookings', 'user_without_bookings'],
    )
    async def test_user_bookings(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # set up
        req = ttftt_engine_context['req']
        if test_case == 'user_with_bookings':
            account = await self._account_with_bookings(conn)
        else:
            account = await self._account_without_bookings(conn)

        req['account'] = account
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert result['data']

        if test_case == 'user_with_bookings':
            assert result['data']['get_bookings']
            first_booking = result['data']['get_bookings'][0]
            assert first_booking['booking_id']
            assert first_booking['slot_start']
            assert first_booking['slot_end']

            if first_booking.get('space'):
                assert first_booking['space']
                assert first_booking['space']['space_name']

            if first_booking.get('venue'):
                assert first_booking['venue']
                assert first_booking['venue']['venue_name']
        else:
            assert not result['data']['get_bookings']


@pytest.mark.asyncio
class TestSpecificBookingByHash(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/specific_booking_by_hash.gql'

    @staticmethod
    async def _get_booking_hash(conn):
        booking_hash = await conn.fetchval(
            """
            select  b.booking_hash
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    "space" s on b.space_id = s.space_id
            where   b.ts_reservation_end is not null
            order by random()
            limit   1;
            """
        )
        assert booking_hash is not None
        return booking_hash

    @staticmethod
    async def _add_booking_payer(db_connected_protocol, booking_hash):
        async with db_connected_protocol.connection.acquire() as conn:
            payer = await conn.fetchrow(
                """
                insert into rel_booking_account(account_id, booking_id, relation_type)
                values (
                    (
                        select  a.account_id
                        from    account a
                        left join rel_booking_account rba on a.account_id = rba.account_id
                        where   rba.account_id is null
                        order by random()
                        limit   1
                    )
                ,   (
                        select booking_id from booking where booking_hash = $1::varchar
                    )
                , 'payer'::bookingaccountrelationtypes
                )
                returning *;
                """,
                booking_hash,
            )
        assert payer

    @pytest.mark.parametrize(
        'has_fake_hash,expected_error',
        [
            (False, not_raises(Exception)),
            (True, pytest.raises(TypeError)),
        ],
    )
    async def test_specific_booking_with_nested_order(
        self,
        expected_error,
        ttftt_engine,
        ttftt_engine_context,
        has_fake_hash,
        db_connected_protocol,
        db_protocol_rollback,
    ):
        conn = db_protocol_rollback.connection
        booking_hash = 'aaaaaaaa'  # invalid hash

        if not has_fake_hash:
            # get valid booking hash
            booking_hash = await self._get_booking_hash(conn)
            # add booking payer
            await self._add_booking_payer(db_connected_protocol, booking_hash)

        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req

        with expected_error:
            variables = {'booking_hash': booking_hash}

            result = await ttftt_engine.execute(
                self._read_gql(),
                variables=variables,
                context=ttftt_engine_context,
            )

            assert result['data']['specific_booking_by_hash'] is not None
            assert result['data']['specific_booking_by_hash']['booking_hash']
            assert result['data']['specific_booking_by_hash']['slot_start']
            assert result['data']['specific_booking_by_hash']['slot_end']
            assert result['data']['specific_booking_by_hash']['order'][
                'order_id'
            ]

            # check the order has price (at least 0.0)
            assert (
                result['data']['specific_booking_by_hash']['order'][
                    'order_total'
                ]
                >= 0.0
            )

            # check order items resolver
            assert result['data']['specific_booking_by_hash']['order'][
                'order_items'
            ]

            # check booker resolver
            assert result['data']['specific_booking_by_hash']['order'][
                'booker'
            ]

            # check payer resolver
            assert result['data']['specific_booking_by_hash']['order']['payer']

            # check vendor resolver
            assert result['data']['specific_booking_by_hash']['order'][
                'vendor'
            ]


@pytest.mark.asyncio
class TestBookingOriginResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/specific_booking_by_origin_id.gql'

    @staticmethod
    async def _get_account(conn, booking_id):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            join    rel_booking_account rba on a.account_id = rba.account_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    booking b on b.booking_id = rba.booking_id
            where   b.booking_id = $1 and a.account_state = 'BOOKER'::accountstates
            limit   1;
            """,
            booking_id,
        )
        assert account
        account = AccountModel(**account)
        return account

    async def test_specific_booking_with_origin_id(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account a on rba.account_id = a.account_id
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            where   a.account_state = 'BOOKER'::accountstates
            and     b.is_deleted is false
            order by random()
            limit   1;
            """
        )
        assert booking_id

        account = await self._get_account(conn, booking_id)

        # add origin_id
        async with db_connected_protocol.connection.acquire() as conn:
            origin_id = await conn.fetchval(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id != $1::int
                            and     b2.is_deleted is false
                            order by random()
                            limit   1
                        )
                where   b.booking_id = $1::int
                returning b.origin_id;
                """,
                booking_id,
            )

        assert booking_id != origin_id

        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'booking_id': booking_id},
            context=ttftt_engine_context,
        )

        assert result['data']['specific_booking'] is not None
        assert result['data']['specific_booking']['booking_id'] == booking_id
        assert (
            result['data']['specific_booking']['origin']['booking_id']
            == origin_id
        )
        assert result['data']['specific_booking']['origin']['order']


@pytest.mark.asyncio
class TestBookingReplacementResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/booking_replacement.gql'

    @staticmethod
    async def _get_account(conn, booking_id):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            join    rel_booking_account rba on a.account_id = rba.account_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    booking b on b.booking_id = rba.booking_id
            where   b.booking_id = $1 and a.account_state = 'BOOKER'::accountstates
            limit   1;
            """,
            booking_id,
        )
        assert account
        account = AccountModel(**account)
        return account

    async def test_booking_replacement_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account a on rba.account_id = a.account_id
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            where   a.account_state = 'BOOKER'::accountstates
            and     b.is_deleted is false
            order by random()
            limit   1;
            """
        )
        assert booking_id

        account = await self._get_account(conn, booking_id)

        # add booking replacement
        async with db_connected_protocol.connection.acquire() as conn:
            replacement_id = await conn.fetchval(
                """
                with random_booking as (
                    select  b2.booking_id
                    from    booking b2
                    where   b2.booking_id != $1::int
                    and     b2.is_deleted is false
                    order by random()
                    limit   1
                )
                update  booking b
                set     origin_id = $1::int
                where   b.booking_id = (select booking_id from random_booking)
                returning b.booking_id;
                """,
                booking_id,
            )

        assert booking_id != replacement_id

        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'booking_id': booking_id},
            context=ttftt_engine_context,
        )

        assert result['data']['specific_booking'] is not None
        assert result['data']['specific_booking']['booking_id'] == booking_id

        assert (
            result['data']['specific_booking']['replacement']['booking_id']
            == replacement_id
        )
        assert result['data']['specific_booking']['replacement']['order']
