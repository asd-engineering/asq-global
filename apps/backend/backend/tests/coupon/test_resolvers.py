"""
backend.tests.coupon.test_resolvers
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestSpaceCouponResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/coupon/queries/get_space_coupon.gql'

    async def test_space_coupon_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        pool = db_connected_protocol.connection
        account_id = account_protocol.account.account_id
        req = ttftt_engine_context['req']
        req['account'] = account_protocol.account
        ttftt_engine_context['req'] = req

        async with pool.acquire() as conn:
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
                order by random()
                limit   1
                returning *;
                """
            )
            assert coupon
            coupon_id = coupon['coupon_id']
            space_id = coupon['space_id']

            await conn.execute(
                """
                insert into rel_account_coupon(account_id, coupon_id, is_used)
                select  $1
                ,       $2
                ,       false;
                """,
                account_id,
                coupon_id,
            )

        variables = {'space_id': space_id}
        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )
        assert result['data']['specific_space']['space_id'] == space_id
        assert (
            result['data']['specific_space']['coupon']['coupon_id']
            == coupon_id
        )

        async with pool.acquire() as conn:
            await conn.execute(
                """
                delete from coupon where coupon_id = $1;
                """,
                coupon_id,
            )


@pytest.mark.asyncio
class TestGetAllVenueCouponsResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/coupon/queries/get_all_venue_coupons.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'coupon_with_venue_id',
            'coupon_with_space_id',
        ],
    )
    async def test_get_all_venue_coupons_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_connected_protocol.connection

        # get vendor account with venues and spaces
        account = await conn.fetchrow(
            """
            select  a.*, o.organisation_id, r.role_type, v.venue_id, s.space_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            where   r.role_type = 'OWNER'::roletype
            and     v.venue_id not in (
                        select  venue_id
                        from    coupon
                        where   venue_id is not null
                    )
            order   by random()
            limit   1;
            """
        )
        assert account
        venue_id = account['venue_id']
        space_id = account['space_id']

        async with db_connected_protocol.connection.acquire() as conn:
            if test_case == 'coupon_with_space_id':
                coupon = await conn.fetchrow(
                    """
                    insert into coupon(space_id, coupon_code, starts_from, discount_percentage)
                    select  $1
                    ,       'ASQ'
                    ,       now() - interval '10 minutes'
                    ,       10
                    returning *;
                    """,
                    space_id,
                )
            else:
                coupon = await conn.fetchrow(
                    """
                    insert into coupon(venue_id, coupon_code, starts_from, discount_percentage)
                    select  $1
                    ,       'ASQ'
                    ,       now() - interval '10 minutes'
                    ,       10
                    returning *;
                    """,
                    venue_id,
                )
            assert coupon

        coupon_id = coupon['coupon_id']
        req = ttftt_engine_context['req']
        req['account'] = AccountModel(**account)
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'venue_id': venue_id},
            context=ttftt_engine_context,
        )
        assert len(result['data']['get_all_venue_coupons']) == 1
        assert (
            result['data']['get_all_venue_coupons'][0]['coupon_id']
            == coupon_id
        )
        if test_case == 'coupon_with_space_id':
            assert (
                result['data']['get_all_venue_coupons'][0]['space']['space_id']
                == space_id
            )
        else:
            assert result['data']['get_all_venue_coupons'][0]['space'] is None

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from coupon where coupon_id = $1;
                """,
                coupon_id,
            )
