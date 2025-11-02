"""
backend.tests.coupon.test_stores
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from datetime import datetime

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import (
    BookingIdProtocol,
    BookingProtocol,
)
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.coupon.extractors.protocols import (
    ExtractedCouponIdProtocol,
    ExtractedCouponCreationFieldsProtocol,
    ExtractedCouponEditFieldsProtocol,
)
from backend.apps.coupon.models import CouponModel
from backend.apps.coupon.stores.added_coupon import AddedCoupon
from backend.apps.coupon.stores.all_coupons import AllVenueCoupons
from backend.apps.coupon.stores.applied_coupon import AppliedCoupon
from backend.apps.coupon.stores.deactivated_coupon import DeactivatedCoupon
from backend.apps.coupon.stores.edited_coupon import EditedCoupon
from backend.apps.coupon.stores.protocols import (
    CouponProtocol,
    CouponsProtocol,
)
from backend.apps.coupon.stores.removed_coupon import RemovedCoupon
from backend.apps.coupon.stores.specific_coupon import (
    LatestActiveUserCoupon,
    SpecificCoupon,
)
from backend.apps.coupon.stores.used_coupon import UsedCoupon
from backend.apps.coupon.validators.models import (
    CouponCreationInputModel,
    CouponEditingInputModel,
)
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.tests.conftest import truncate_table, not_raises
from backend.tests.coupon import COUPON_MOCK
from backend.utils.exceptions import ApiAccessError, JsonBadRequest

TEST_COUPON_DETAILS = CouponModel(**COUPON_MOCK)


@pytest.mark.asyncio
class TestAppliedCoupon:
    @staticmethod
    async def _get_coupon_protocol(conn, test_case):
        coupon = await conn.fetchrow(
            """
            insert into coupon(
                venue_id, space_id, coupon_code, starts_from, discount_percentage, usage_limit, is_active
            )
            select  $1
            ,       case when $6 is true then null else s.space_id end
            ,       $2
            ,       now() - interval '1 hour'
            ,       $3
            ,       $4
            ,       $5
            from    "space" s
            order by random()
            limit   1
            returning *;
            """,
            TEST_COUPON_DETAILS.venue_id
            if test_case != 'general_coupon_applied'
            else None,
            TEST_COUPON_DETAILS.coupon_code,
            TEST_COUPON_DETAILS.discount_percentage,
            TEST_COUPON_DETAILS.usage_limit,
            TEST_COUPON_DETAILS.is_active,
            test_case == 'general_coupon_applied',
        )
        assert coupon

        return CouponProtocol(coupon=CouponModel(**coupon))

    @pytest.mark.parametrize(
        'test_case',
        [
            'coupon_applied',
            'general_coupon_applied',
            'coupon_applied_again',
        ],
    )
    async def test_applied_coupon(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        account = account_protocol.account
        account_id = account.account_id
        mocked_aiohttp_request['account'] = account

        store = AppliedCoupon(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        coupon_protocol = await self._get_coupon_protocol(conn, test_case)
        store.input(coupon_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CouponProtocol)
        assert result.coupon

        # check `rel_account_coupon` relation was created and `times_applied` value increased
        rel = await conn.fetch(
            """
            select  *
            from    rel_account_coupon
            where   account_id = $1
            and     coupon_id = $2;
            """,
            account_id,
            result.coupon.coupon_id,
        )
        assert len(rel) == 1
        assert not rel[0]['is_used']

        assert result.coupon.times_applied == 1  # incremented
        assert not result.coupon.times_used  # not incremented

        if test_case == 'coupon_applied_again':
            result = await store.output()
            assert result.coupon.times_applied == 2  # incremented
            assert not result.coupon.times_used  # not incremented
            assert (
                len(
                    await conn.fetch(
                        """
                    select * from rel_account_coupon;
                    """
                    )
                )
                == 2
            )


@pytest.mark.asyncio
class TestLatestActiveUserCoupon:
    @staticmethod
    async def _get_space_and_venue_id(conn):
        result = await conn.fetchrow(
            """
            select  s.space_id, v.venue_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            order by random()
            limit   1;
            """
        )
        assert result

        return result['space_id'], result['venue_id']

    @staticmethod
    async def _create_coupon(conn, test_case, account_id, space_id, venue_id):
        if test_case == 'space_has_space_coupon_activated':
            venue_id = None
        elif test_case == 'space_has_venue_coupon_activated':
            space_id = None

        coupon = await conn.fetchrow(
            """
            insert into coupon(
                venue_id, space_id, coupon_code, starts_from, discount_percentage, usage_limit,
                times_applied
            )
            select  $1
            ,       $2
            ,       $3
            ,       now() - interval '10 minutes'
            ,       $4
            ,       1
            ,       1
            returning *;
            """,
            venue_id,
            space_id,
            TEST_COUPON_DETAILS.coupon_code,
            TEST_COUPON_DETAILS.discount_percentage,
        )
        assert coupon

        if test_case != 'coupon_is_not_applied':
            await conn.execute(
                """
                insert into rel_account_coupon(account_id, coupon_id, is_used)
                select  case when $3::boolean is true then a.account_id else $1::int end
                ,       $2::int
                ,       $4::boolean
                from    account a
                where   a.account_id <> $1
                order by random()
                limit   1;
                """,
                account_id,
                coupon['coupon_id'],
                test_case == 'coupon_applied_by_another_user',
                test_case == 'coupon_is_already_used',
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'space_has_space_coupon_activated',
            'space_has_venue_coupon_activated',
            'coupon_applied_by_another_user',
            'coupon_is_already_used',
            'coupon_is_not_applied',
        ],
    )
    async def test_latest_active_user_coupon(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        account = account_protocol.account
        account_id = account.account_id
        mocked_aiohttp_request['account'] = account

        store = LatestActiveUserCoupon(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        space_id, venue_id = await self._get_space_and_venue_id(conn)

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        await self._create_coupon(
            conn, test_case, account_id, space_id, venue_id
        )

        result = await store.output()
        assert isinstance(result, CouponProtocol)
        assert bool(result.coupon) == (
            test_case
            not in (
                'coupon_applied_by_another_user',
                'coupon_is_already_used',
                'coupon_is_not_applied',
            )
        )


@pytest.mark.asyncio
class TestUsedCoupon:
    @staticmethod
    async def _get_booking_protocol(conn, test_case):
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account a on rba.account_id = a.account_id
            where   b.booking_status = $1::bookingstatuses
            order by random()
            limit   1;
            """,
            BookingStatusTypes.PENDING.value
            if test_case == 'booking_status_is_not_paid'
            else BookingStatusTypes.PAID.value,
        )
        assert booking

        return BookingProtocol(booking=BookingModel(**booking))

    @staticmethod
    async def _create_coupon(conn, test_case, booking_id):
        coupon = await conn.fetchrow(
            """
            insert into coupon(
                space_id, coupon_code, starts_from, discount_percentage,
                usage_limit, times_applied, is_active
            )
            select  s.space_id
            ,       'ASQ'
            ,       now() - interval '10 minutes'
            ,       10
            ,       1
            ,       1
            ,       true
            from    "space" s
            join    booking b on s.space_id = b.space_id
            where   b.booking_id = $1::int
            returning *;
            """,
            booking_id,
        )
        assert coupon
        coupon_id = coupon['coupon_id']

        if test_case != 'no_relation_created':
            await conn.execute(
                """
                insert into rel_account_coupon(account_id, coupon_id, is_used)
                select  a.account_id
                ,       $2
                ,       false
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                join    booking b on rba.booking_id = b.booking_id
                where   b.booking_id = $1::int
                order by random()
                limit   1;
                """,
                booking_id,
                coupon_id,
            )

        if test_case != 'no_coupon_applied_for_booking':
            await conn.execute(
                """
                update  booking b
                set     booking_meta = jsonb_build_object(
                            'coupon', row_to_json(c.*)
                        )
                from    coupon c
                where   c.coupon_id = $1::int
                and     b.booking_id = $2::int;
                """,
                coupon_id,
                booking_id,
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'coupon_is_used_successfully',
            'no_coupon_applied_for_booking',
            'no_relation_created',
            'booking_status_is_not_paid',
            'coupon_is_for_free_booking',
        ],
    )
    async def test_used_coupon(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        await truncate_table(conn, 'coupon', is_cascade=True)

        store = UsedCoupon()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        booking_protocol = await self._get_booking_protocol(conn, test_case)
        booking_id = booking_protocol.booking.booking_id

        if test_case == 'coupon_is_for_free_booking':
            store.input(booking_protocol)
        else:
            extracted_booking_id_protocol = BookingIdProtocol(
                booking_id=booking_id
            )
            store.input(extracted_booking_id_protocol)

        assert store.is_active()

        await self._create_coupon(conn, test_case, booking_id)

        result = await store.output()
        assert isinstance(result, BookingIdProtocol)
        assert result.booking_id

        # check `rel_account_coupon` record
        rel = await conn.fetchrow(
            """
            select  *
            from    rel_account_coupon
            limit   1;
            """
        )
        if test_case in (
            'coupon_is_used_successfully',
            'coupon_is_for_free_booking',
        ):
            assert rel['is_used']
            assert rel['times_used']

        # check `times_used` of the coupon is incremented
        assert (
            bool(
                await conn.fetchval(
                    """
                select times_used from coupon limit 1;
                """
                )
            )
            == (
                test_case
                in (
                    'coupon_is_used_successfully',
                    'coupon_is_for_free_booking',
                )
            )
        )


@pytest.mark.asyncio
class TestSpecificCoupon:
    @staticmethod
    async def _get_extracted_coupon_id_protocol(conn, test_case):
        coupon_id = None

        if test_case == 'valid_id':
            coupon = await conn.fetchrow(
                """
                insert into coupon(
                    space_id, coupon_code, starts_from, discount_percentage,
                    usage_limit, times_applied, is_active
                )
                select  s.space_id
                ,       'ASQ'
                ,       now()
                ,       10
                ,       1
                ,       0
                ,       true
                from    "space" s
                order by random()
                limit   1
                returning *;
                """,
            )
            assert coupon
            coupon_id = coupon['coupon_id']

        return ExtractedCouponIdProtocol(coupon_id=coupon_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_id',
            'invalid_id',
        ],
    )
    async def test_specific_coupon(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        await truncate_table(conn, 'coupon', is_cascade=True)

        store = SpecificCoupon()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_coupon_id_protocol = (
            await self._get_extracted_coupon_id_protocol(conn, test_case)
        )
        store.input(extracted_coupon_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CouponProtocol)
        assert bool(result.coupon) == (test_case == 'valid_id')


@pytest.mark.asyncio
class TestRemovedCoupon:
    @staticmethod
    async def _get_extracted_coupon_id_protocol(conn, test_case):
        coupon_id = await conn.fetchval(
            """
            select  c.coupon_id
            from    coupon c
            order by random()
            limit   1;
            """
        )
        assert coupon_id

        return ExtractedCouponIdProtocol(coupon_id=coupon_id)

    @staticmethod
    async def _create_coupon_account_relation(
        conn, test_case, account_id, coupon_id
    ):
        if test_case == 'no_relation_created':
            return

        if test_case == 'another_account_has_coupon':
            account_id = await conn.fetchval(
                """
                select  a.account_id
                from    account a
                where   a.account_id <> $1
                order by random()
                limit   1;
                """,
                account_id,
            )

        await conn.execute(
            """
            insert into rel_account_coupon(account_id, coupon_id, is_used)
            select  $1, $2, $3;
            """,
            account_id,
            coupon_id,
            test_case == 'coupon_is_already_used',
        )

        await conn.execute(
            """
            update coupon set times_applied = 1, times_used = $2 where coupon_id = $1;
            """,
            coupon_id,
            test_case == 'coupon_is_already_used',
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'coupon_is_successfully_removed',
            'no_relation_created',
            'coupon_is_already_used',
            'another_account_has_coupon',
        ],
    )
    async def test_removed_coupon(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        mocked_aiohttp_request['account'] = account_protocol.account

        store = RemovedCoupon(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_coupon_id = await self._get_extracted_coupon_id_protocol(
            conn, test_case
        )
        store.input(extracted_coupon_id)
        assert store.is_active()

        await self._create_coupon_account_relation(
            conn,
            test_case,
            account_protocol.account.account_id,
            extracted_coupon_id.coupon_id,
        )

        result = await store.output()
        assert isinstance(result, CouponProtocol)
        assert bool(result.coupon) == (
            test_case == 'coupon_is_successfully_removed'
        )

        assert (
            bool(
                await conn.fetchval(
                    """
                select times_applied from coupon where coupon_id = $1;
                """,
                    extracted_coupon_id.coupon_id,
                )
            )
            == (
                test_case
                in ('coupon_is_already_used', 'another_account_has_coupon')
            )
        )


@pytest.mark.asyncio
class TestAllVenueCoupons:
    @staticmethod
    async def _get_vendor_account(conn, test_case):
        coupon = await conn.fetchrow(
            """
            select  c.*
            from    coupon c
            where   c.venue_id is not null
            and     c.space_id is null
            order by random()
            limit   1;
            """
        )
        assert coupon

        account = await conn.fetchrow(
            """
            select  a.*, o.organisation_id, r.role_type
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "role" r on aor.role_id = r.role_id
            where   r.role_type = 'OWNER'::roletype
            and     v.venue_id = $1;
            """,
            coupon['venue_id'],
        )
        assert account

        if test_case == 'team_member_can_access_own_coupons':
            await conn.execute(
                """
                update  account_organisation_role aor
                set     role_id = 2
                where   aor.account_id = $1 and aor.organisation_id = $2;
                """,
                account['account_id'],
                account['organisation_id'],
            )

        account = AccountModel(**account)
        account.account_state = UserRoleStates.VENDOR

        if test_case == 'vendor_has_no_coupons':
            await conn.execute(
                """
                delete from coupon where coupon_id = $1;
                """,
                coupon['coupon_id'],
            )
        elif test_case == 'account_has_no_organisation_id':
            account.organisation_id = None
        elif test_case == 'account_is_not_vendor':
            account.account_state = UserRoleStates.BOOKER

        return account, coupon['venue_id']

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('vendor_can_access_own_coupons', not_raises(Exception)),
            ('team_member_can_access_own_coupons', not_raises(Exception)),
            ('vendor_has_no_coupons', not_raises(Exception)),
            ('account_has_no_organisation_id', pytest.raises(ApiAccessError)),
            ('account_is_not_vendor', pytest.raises(ApiAccessError)),
            ('invalid_venue_id', not_raises(Exception)),
        ],
    )
    async def test_all_venue_coupons(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        account, venue_id = await self._get_vendor_account(conn, test_case)
        req['account'] = account

        store = AllVenueCoupons(request=req)

        if test_case == 'invalid_venue_id':
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    organisation o on v.organisation_id = o.organisation_id
                where   o.organisation_id <> $1
                order by random()
                limit   1;
                """,
                account.organisation_id,
            )
            assert venue_id

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, CouponsProtocol)

            if test_case in ('vendor_has_no_coupons', 'invalid_venue_id'):
                assert not result.coupons
            else:
                assert len(result.coupons) == 1


@pytest.mark.asyncio
class TestDeactivatedCoupon:
    @staticmethod
    async def _get_vendor_account(conn, test_case):
        coupon = await conn.fetchrow(
            """
            select  c.*, o.organisation_id, a.account_id
            from    coupon c
            join    venue v on c.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            join    "role" r on aor.role_id = r.role_id
            where   c.venue_id is not null
            and     c.space_id is null
            and     c.is_active is true
            and     r.role_type = 'OWNER'::roletype
            order by random()
            limit   1;
            """
        )
        assert coupon
        account_id = coupon['account_id']

        account = await conn.fetchrow(
            """
            select  a.*, o.organisation_id, r.role_type
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    "role" r on aor.role_id = r.role_id
            where   a.account_id = $1;
            """,
            account_id,
        )
        assert account

        if test_case == 'vendor_can_deactivate_space_coupon':
            await conn.execute(
                """
                update  coupon c
                set     venue_id = null
                ,       space_id = (
                            select  s.space_id
                            from    "space" s
                            join    venue v on s.venue_id = v.venue_id
                            join    organisation o on v.organisation_id = o.organisation_id
                            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                            join    account a on aor.account_id = a.account_id
                            where   a.account_id = $1
                            order by random()
                            limit   1
                        )
                where   c.coupon_id = $2;
                """,
                account['account_id'],
                coupon['coupon_id'],
            )

        if test_case == 'team_member_can_deactivate_coupon':
            await conn.execute(
                """
                update  account_organisation_role aor
                set     role_id = 2
                where   aor.account_id = $1 and aor.organisation_id = $2;
                """,
                account['account_id'],
                account['organisation_id'],
            )

        account = AccountModel(**account)
        account.account_state = UserRoleStates.VENDOR

        return account, coupon['coupon_id']

    @pytest.mark.parametrize(
        'test_case',
        [
            'vendor_can_deactivate_venue_coupon',
            'vendor_can_deactivate_space_coupon',
            'team_member_can_deactivate_coupon',
        ],
    )
    async def test_deactivated_coupon(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        account, coupon_id = await self._get_vendor_account(conn, test_case)
        req['account'] = account

        store = DeactivatedCoupon(request=req)

        extracted_coupon_id_protocol = ExtractedCouponIdProtocol(
            coupon_id=coupon_id
        )
        store.input(extracted_coupon_id_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CouponProtocol)

        assert result.coupon
        assert not result.coupon.is_active
        assert not await conn.fetchval(
            """
            select is_active from coupon where coupon_id = $1;
            """,
            coupon_id,
        )


@pytest.mark.asyncio
class TestAddedCoupon:
    @staticmethod
    async def _get_space_and_venue_id(conn, test_case):
        space_id, venue_id = None, None

        if test_case == 'can_create_venue_coupon':
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                left join coupon c on v.venue_id = c.venue_id
                where   c.venue_id is null
                order by random()
                limit   1;
                """
            )
            assert venue_id
        else:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                left join coupon c on s.space_id = c.space_id
                where   c.space_id is null
                order by random()
                limit   1;
                """
            )
            assert space_id

        return space_id, venue_id

    @pytest.mark.parametrize(
        'test_case',
        [
            'can_create_venue_coupon',
            'can_create_space_coupon',
            'can_add_the_same_coupon_code_but_for_different_organisation',
        ],
    )
    async def test_added_coupon(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = AddedCoupon()

        space_id, venue_id = await self._get_space_and_venue_id(
            conn, test_case
        )

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        coupon_protocol = CouponProtocol(coupon=None)
        store.input(coupon_protocol)
        assert not store.is_active()

        coupon_code = 'test'
        if (
            test_case
            == 'can_add_the_same_coupon_code_but_for_different_organisation'
        ):
            coupon_code = await conn.fetchval(
                """
                select  c.coupon_code
                from    coupon c
                order by random()
                limit   1;
                """
            )
            assert coupon_code

        _coupon = {
            'coupon_code': coupon_code,
            'discount_percentage': 10,
            'starts_from': f'{datetime.now():%Y-%m-%d %H:%M}',
            'is_active': True,
            'is_multi_use': False,
        }

        extracted_coupon_creation_fields_protocol = (
            ExtractedCouponCreationFieldsProtocol(
                coupon_fields=CouponCreationInputModel(**_coupon)
            )
        )
        store.input(extracted_coupon_creation_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CouponProtocol)
        assert result.coupon.venue_id == venue_id
        assert result.coupon.space_id == space_id
        assert result.coupon.coupon_code == coupon_code
        assert result.coupon.usage_limit == 1


@pytest.mark.asyncio
class TestEditedCoupon:
    @staticmethod
    async def _get_space_and_venue_id(conn, test_case):
        space_id, venue_id = None, None

        coupon = await conn.fetchrow(
            """
            select  c.*
            from    coupon c
            where   c.venue_id is not null
            and     c.space_id is null
            order by random()
            limit   1;
            """
        )
        assert coupon

        if test_case == 'can_update_venue_id':
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                where   v.venue_id <> $1
                order by random()
                limit   1;
                """,
                coupon['venue_id'],
            )
            assert venue_id
        elif test_case == 'can_update_space_id':
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                where   s.venue_id <> $1
                order by random()
                limit   1;
                """,
                coupon['venue_id'],
            )
            assert space_id

        return space_id, venue_id, coupon['coupon_id']

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('can_update_space_id', not_raises(Exception)),
            ('can_update_venue_id', not_raises(Exception)),
            ('no_space_or_venue_id', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_edited_coupon(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = EditedCoupon()

        space_id, venue_id, coupon_id = await self._get_space_and_venue_id(
            conn, test_case
        )

        extracted_coupon_id_protocol = ExtractedCouponIdProtocol(
            coupon_id=coupon_id
        )
        store.input(extracted_coupon_id_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        coupon_protocol = CouponProtocol(coupon=None)
        store.input(coupon_protocol)
        assert not store.is_active()

        new_date = f'{datetime.now():%Y-%m-%d %H:%M}'
        _coupon = {
            'coupon_code': 'test',
            'discount_percentage': 99,
            'starts_from': new_date,
            'expires_at': new_date,
            'usage_limit': 5,
            'is_active': True,
            'is_multi_use': True,
        }
        extracted_coupon_edit_fields_protocol = (
            ExtractedCouponEditFieldsProtocol(
                coupon_fields=CouponEditingInputModel(**_coupon)
            )
        )
        print(extracted_coupon_edit_fields_protocol)
        store.input(extracted_coupon_edit_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, CouponProtocol)
            assert result.coupon.coupon_id == coupon_id
            assert result.coupon.space_id == space_id
            assert result.coupon.venue_id == venue_id
            assert result.coupon.coupon_code == 'test'
            assert result.coupon.usage_limit == 5
            assert result.coupon.discount_percentage == 99
            assert result.coupon.is_active
            assert result.coupon.is_multi_use
