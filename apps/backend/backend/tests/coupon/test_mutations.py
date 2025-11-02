"""
backend.tests.coupon.test_mutations
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.coupon import COUPON_MOCK


@pytest.mark.asyncio
class TestApplyCouponMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/coupon/queries/apply_coupon.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'venue_coupon',
            'space_coupon',
        ],
    )
    async def test_apply_coupon(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        account_protocol,  # conftest fixture,
        test_case,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            space_details = await conn.fetchrow(
                """
                select  s.space_id, v.venue_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                order by random()
                limit   1;
                """
            )
            assert space_details
            space_id = space_details['space_id']
            venue_id = space_details['venue_id']

            await conn.execute(
                """
                insert into coupon(
                    venue_id, space_id, coupon_code, starts_from, discount_percentage,
                    usage_limit, times_applied, is_active
                )
                select  $1
                ,       $2
                ,       $3
                ,       now() - interval '10 minutes'
                ,       10
                ,       1
                ,       1
                ,       true
                from    venue v
                where   (v.venue_id = $1 or v.venue_id = (select venue_id from "space" where space_id = $2))
                order by random()
                limit   1;
                """,
                venue_id if test_case == 'venue_coupon' else None,
                space_id if test_case == 'space_coupon' else None,
                COUPON_MOCK['coupon_code'],
            )

        req = ttftt_engine_context['req']
        req['account'] = account_protocol.account
        ttftt_engine_context['req'] = req

        variables = {
            'code': COUPON_MOCK['coupon_code'],
            'space_id': space_id,
        }

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )

        assert result['data']['apply_coupon']['coupon_id']
        assert (
            result['data']['apply_coupon']['coupon_code']
            == COUPON_MOCK['coupon_code']
        )

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from coupon where coupon_id = $1;
                """,
                result['data']['apply_coupon']['coupon_id'],
            )


@pytest.mark.asyncio
class TestRemoveCouponMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/coupon/queries/remove_coupon.gql'

    async def test_remove_coupon_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        account_protocol,  # conftest fixture,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            coupon_id = await conn.fetchval(
                """
                insert into coupon(space_id, coupon_code, starts_from, discount_percentage, times_applied)
                select  s.space_id, 'test', now(), 50, 1
                from    "space" s
                order by random()
                limit   1
                returning coupon_id
                """
            )
            assert coupon_id

            await conn.execute(
                """
                insert into rel_account_coupon(account_id, coupon_id, is_used)
                select  $1, $2 , false;
                """,
                account_protocol.account.account_id,
                coupon_id,
            )

        req = ttftt_engine_context['req']
        req['account'] = account_protocol.account
        ttftt_engine_context['req'] = req

        variables = {
            'coupon_id': coupon_id,
        }

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )

        assert result['data']['remove_coupon']['coupon_id']

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from coupon where coupon_id = $1;
                """,
                result['data']['remove_coupon']['coupon_id'],
            )


@pytest.mark.asyncio
class TestDeactivateCouponMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/coupon/queries/deactivate_coupon.gql'

    async def test_deactivate_coupon_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            coupon = await conn.fetchrow(
                """
                insert into coupon(space_id, coupon_code, starts_from, discount_percentage, is_active)
                select  s.space_id
                ,       'ASQ'
                ,       now() - interval '10 minutes'
                ,       10
                ,       true
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                join    "role" r on aor.role_id = r.role_id
                where   r.role_type = 'OWNER'::roletype
                order by random()
                limit   1
                returning *;
                """
            )
            account = await conn.fetchrow(
                """
                select  a.*, o.organisation_id, r.role_type
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    "role" r on aor.role_id = r.role_id
                join    venue v on o.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id
                where   r.role_type = 'OWNER'::roletype
                and     s.space_id = $1;
                """,
                coupon['space_id'],
            )
            assert coupon
            assert account

            coupon_id = coupon['coupon_id']

        req = ttftt_engine_context['req']
        req['account'] = AccountModel(**account)
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'coupon_id': coupon_id},
            context=ttftt_engine_context,
        )
        assert result['data']['deactivate_coupon']['coupon_id'] == coupon_id
        assert not result['data']['deactivate_coupon']['is_active']

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from coupon where coupon_id = $1;
                """,
                coupon_id,
            )


@pytest.mark.asyncio
class TestAddCouponMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/coupon/queries/add_coupon.gql'

    async def test_add_coupon_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        account_protocol,  # conftest fixture,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                order by random()
                limit   1;
                """
            )
            assert space_id

        req = ttftt_engine_context['req']
        req['account'] = account_protocol.account
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'input': {
                    'space_id': space_id,
                    'coupon_code': COUPON_MOCK['coupon_code'],
                    'starts_from': f'{COUPON_MOCK["starts_from"]:%Y-%m-%d %H:%M}',
                    'discount_percentage': COUPON_MOCK['discount_percentage'],
                    'is_active': COUPON_MOCK['is_active'],
                    'is_multi_use': False,
                    'expires_at': None,
                    'venue_id': None,
                }
            },
            context=ttftt_engine_context,
        )
        assert (
            result['data']['add_coupon']['coupon_code']
            == COUPON_MOCK['coupon_code']
        )
        assert result['data']['add_coupon']['is_active']
        assert result['data']['add_coupon']['space']['space_id'] == space_id

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from coupon where coupon_id = $1;
                """,
                result['data']['add_coupon']['coupon_id'],
            )


@pytest.mark.asyncio
class TestEditCouponMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/coupon/queries/edit_coupon.gql'

    async def test_edit_coupon_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        account_protocol,  # conftest fixture,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            coupon = await conn.fetchrow(
                """
                insert into coupon(space_id, coupon_code, starts_from, discount_percentage, is_active)
                select  s.space_id
                ,       'ASQ'
                ,       now() - interval '10 minutes'
                ,       50
                ,       false
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                order by random()
                limit   1
                returning *;
                """
            )
            assert coupon

            coupon_space_id = coupon['space_id']
            new_space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                where   s.space_id != $1
                order by random()
                limit   1;
                """,
                coupon_space_id,
            )
            assert new_space_id

        req = ttftt_engine_context['req']
        req['account'] = account_protocol.account
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'input': {
                    'coupon_id': coupon['coupon_id'],
                    'space_id': new_space_id,
                    'coupon_code': COUPON_MOCK['coupon_code'],
                    'discount_percentage': COUPON_MOCK['discount_percentage'],
                    'is_active': COUPON_MOCK['is_active'],
                }
            },
            context=ttftt_engine_context,
        )
        assert (
            result['data']['edit_coupon']['coupon_id'] == coupon['coupon_id']
        )
        assert (
            result['data']['edit_coupon']['coupon_code']
            == COUPON_MOCK['coupon_code']
        )
        assert result['data']['edit_coupon']['is_active']
        assert (
            result['data']['edit_coupon']['discount_percentage']
            == COUPON_MOCK['discount_percentage']
        )
        assert (
            result['data']['edit_coupon']['space']['space_id'] == new_space_id
        )

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from coupon where coupon_id = $1;
                """,
                result['data']['edit_coupon']['coupon_id'],
            )
