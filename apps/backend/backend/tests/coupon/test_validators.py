"""
backend.tests.coupon.test_validators
"""

import datetime
import json

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.coupon.extractors.protocols import (
    ExtractedCouponCodeProtocol,
    ExtractedCouponCreationFieldsProtocol,
    ExtractedCouponEditFieldsProtocol,
    ExtractedCouponIdProtocol,
)
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.coupon.validators.models import (
    CouponCreationInputModel,
    CouponEditingInputModel,
)
from backend.apps.coupon.validators.valid_coupon_code import (
    ValidCouponCode,
    ValidCouponCodeForCreation,
    ValidCouponCodeForEditing,
)
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.utils.exceptions import JsonBadRequest, TooManyRequestsError
from backend.tests.conftest import (
    not_raises,
    truncate_table,
    make_mocked_request,
)


TEST_COUPON_CODE = 'ASQ Global'


@pytest.mark.asyncio
class TestValidCouponCode:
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
    async def _create_coupon(
        conn, test_case, space_id, venue_id, account_id, coupon_code
    ):
        if test_case == 'no_such_coupon_for_space':
            space_id = await conn.fetchval(
                """
                select space_id from "space" where space_id <> $1;
                """,
                space_id,
            )
            assert space_id
            venue_id = None
        elif test_case == 'no_such_coupon_for_venue':
            venue_id = await conn.fetchval(
                """
                select venue_id from venue where venue_id <> $1;
                """,
                venue_id,
            )
            assert venue_id
            space_id = None
        elif test_case == 'valid_space_coupon':
            venue_id = None
        elif test_case == 'valid_venue_coupon':
            space_id = None
        elif test_case == 'valid_general_coupon':
            space_id = None
            venue_id = None

        coupon = await conn.fetchrow(
            """
            insert into coupon(
                venue_id, space_id, coupon_code, starts_from,
                expires_at, discount_percentage, is_active, times_used, is_multi_use
            )
            select  $1
            ,       $2
            ,       $3
            ,       $4
            ,       $5
            ,       $6
            ,       $7
            ,       $8
            ,       $9
            returning *;
            """,
            venue_id,
            space_id,
            coupon_code
            if test_case
            not in (
                'bad_coupon_code',
                'max_failures_reached_cooldown_passed_bad_code_again',
            )
            else 'Bad code',
            datetime.datetime.now() - datetime.timedelta(hours=2)
            if test_case != 'coupon_is_not_started_yet'
            else datetime.datetime.now() + datetime.timedelta(days=1),
            None
            if test_case != 'coupon_has_already_expired'
            else datetime.datetime.now() - datetime.timedelta(hours=1),
            10,
            test_case != 'coupon_is_not_active',
            0 if test_case != 'usage_limit_reached' else 1,
            test_case == 'multi_use_coupon',
        )
        assert coupon

        if test_case == 'coupon_is_already_activated':
            await conn.execute(
                """
                insert into rel_account_coupon(account_id, coupon_id, is_used)
                select $1, $2, true
                """,
                account_id,
                coupon['coupon_id'],
            )

    @staticmethod
    async def _manage_failures(test_case, cache, key):
        failures = {
            'attempts': 3,
            'ts_cooldown': (
                datetime.datetime.now() + datetime.timedelta(minutes=10)
            ).timestamp(),
        }
        if test_case == 'coupon_code_attempts_limit_reached':
            await cache.set(key, json.dumps(failures))
        elif test_case in (
            'max_failures_reached_but_cooldown_passed',
            'max_failures_reached_cooldown_passed_bad_code_again',
        ):
            # max attempts reached but cooldown passed
            failures['ts_cooldown'] = (
                datetime.datetime.now() - datetime.timedelta(minutes=20)
            ).timestamp()
            await cache.set(key, json.dumps(failures))

        return

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_space_coupon', not_raises(Exception)),
            ('valid_general_coupon', not_raises(Exception)),
            ('valid_venue_coupon', not_raises(Exception)),
            ('multi_use_coupon', not_raises(Exception)),
            (
                'coupon_code_attempts_limit_reached',
                pytest.raises(TooManyRequestsError),
            ),
            (
                'max_failures_reached_but_cooldown_passed',
                not_raises(Exception),
            ),
            (
                'max_failures_reached_cooldown_passed_bad_code_again',
                pytest.raises(JsonBadRequest),
            ),
            ('no_space_id', pytest.raises(JsonBadRequest)),
            ('no_such_coupon_for_space', pytest.raises(JsonBadRequest)),
            ('no_such_coupon_for_venue', pytest.raises(JsonBadRequest)),
            ('coupon_is_not_active', pytest.raises(JsonBadRequest)),
            ('coupon_is_not_started_yet', pytest.raises(JsonBadRequest)),
            ('coupon_has_already_expired', pytest.raises(JsonBadRequest)),
            ('coupon_is_already_activated', pytest.raises(JsonBadRequest)),
            ('bad_coupon_code', pytest.raises(JsonBadRequest)),
            ('usage_limit_reached', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_valid_coupon_code(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        account = account_protocol.account
        account_id = account.account_id
        mocked_aiohttp_request['account'] = account
        cache = mocked_aiohttp_request.app['redis']
        key = f'coupon_code_failures:{account_id}'

        await truncate_table(conn, 'coupon', is_cascade=True)

        validator = ValidCouponCode(request=mocked_aiohttp_request)

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        space_id, venue_id = await self._get_space_and_venue_id(conn)
        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id if test_case != 'no_space_id' else None
        )
        validator.input(extracted_space_id_protocol)
        assert not validator.is_active()

        extracted_coupon_code_protocol = ExtractedCouponCodeProtocol(
            coupon_code=TEST_COUPON_CODE
        )
        validator.input(extracted_coupon_code_protocol)
        assert validator.is_active()
        coupon_code = extracted_coupon_code_protocol.coupon_code

        await self._create_coupon(
            conn, test_case, space_id, venue_id, account_id, coupon_code
        )
        await self._manage_failures(test_case, cache, key)

        with expected_error:
            result = await validator.output()
            assert isinstance(result, CouponProtocol)
            assert result.coupon
            assert result.coupon.coupon_code == coupon_code

        if test_case in (
            'no_such_coupon_for_space',
            'no_such_coupon_for_venue',
            'coupon_is_not_active',
            'coupon_is_not_started_yet',
            'coupon_has_already_expired',
            'coupon_is_already_activated',
            'bad_coupon_code',
            'usage_limit_reached',
        ):
            failed_attempts = await cache.get(key)
            failures = json.loads(failed_attempts)
            assert failures['attempts'] == 1
        elif test_case == 'max_failures_reached_but_cooldown_passed':
            failed_attempts = await cache.get(key)
            assert not failed_attempts
        elif (
            test_case == 'max_failures_reached_cooldown_passed_bad_code_again'
        ):
            failed_attempts = await cache.get(key)
            failures = json.loads(failed_attempts)
            assert failures['attempts'] == 4


@pytest.mark.asyncio
class TestValidCouponCodeForCreation:
    @staticmethod
    async def _get_test_data(conn, test_case):
        space_id, venue_id, coupon_code = None, None, 'Unique coupon code'

        if test_case == 'space_and_venue_id_provided':
            return 1, 2, coupon_code

        if test_case == 'no_such_coupon':
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                where   v.venue_id not in (
                            select  venue_id
                            from    coupon
                            where   venue_id is not null
                        )
                order by random()
                limit   1;
                """
            )
            assert venue_id
        elif test_case == 'venue_coupon_exists':
            venue_coupon = await conn.fetchrow(
                """
                select  c.*
                from    coupon c
                where   c.venue_id is not null
                order by random()
                limit   1;
                """
            )
            assert venue_coupon
            venue_id = venue_coupon['venue_id']
            coupon_code = venue_coupon['coupon_code']
        elif test_case == 'space_coupon_exists':
            venue_coupon = await conn.fetchrow(
                """
                select  c.*
                from    coupon c
                where   c.venue_id is not null
                order by random()
                limit   1;
                """
            )
            assert venue_coupon
            space_coupon = await conn.fetchrow(
                """
                update  coupon c
                set     space_id = (
                            select  s.space_id
                            from    "space" s
                            where   s.venue_id = $1
                            order by random()
                            limit   1
                        )
                ,       venue_id = null
                where   c.coupon_id = $2
                returning c.*;
                """,
                venue_coupon['venue_id'],
                venue_coupon['coupon_id'],
            )
            assert space_coupon
            space_id = space_coupon['space_id']
            coupon_code = space_coupon['coupon_code']

        return space_id, venue_id, coupon_code

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('no_such_coupon', not_raises(Exception)),
            ('venue_coupon_exists', pytest.raises(JsonBadRequest)),
            ('space_coupon_exists', pytest.raises(JsonBadRequest)),
            ('no_space_or_venue_id', pytest.raises(JsonBadRequest)),
            ('space_and_venue_id_provided', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_valid_coupon_code_for_creation(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        validator = ValidCouponCodeForCreation()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        space_id, venue_id, coupon_code = await self._get_test_data(
            conn, test_case
        )

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        validator.input(extracted_space_id_protocol)
        assert not validator.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        validator.input(extracted_venue_id_protocol)
        assert not validator.is_active()

        _fields = {
            'coupon_code': coupon_code,
            'starts_from': f'{datetime.datetime.now():%Y-%m-%d %H:%M}',
            'expires_at': None,
            'discount_percentage': 10,
            'is_active': True,
            'is_multi_use': False,
        }

        extracted_coupon_creation_fields_protocol = (
            ExtractedCouponCreationFieldsProtocol(
                coupon_fields=CouponCreationInputModel(**_fields)
            )
        )
        validator.input(extracted_coupon_creation_fields_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, CouponProtocol)
            assert not result.coupon


@pytest.mark.asyncio
class TestValidCouponCodeForEditing:
    @staticmethod
    async def _get_test_data(conn, test_case):
        coupon = await conn.fetchrow(
            """
            select  c.*, s.space_id, o.organisation_id
            from    coupon c
            join    venue v on c.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            where   c.venue_id is not null
            order by random()
            limit   1;
            """
        )
        assert coupon
        coupon_code = coupon['coupon_code']
        coupon_id = coupon['coupon_id']
        organisation_id = coupon['organisation_id']

        if test_case == 'no_such_coupon':
            coupon_code = 'Unique coupon code'
        elif test_case == 'no_coupon_code_provided':
            coupon_code = None
        elif test_case in ('has_such_venue_coupon', 'has_such_space_coupon'):
            # add another venue to the organisation
            another_venue = await conn.fetchrow(
                """
                select  v.venue_id, s.space_id
                from    venue v
                join    "space" s on v.venue_id = s.venue_id
                where   v.organisation_id <> $1
                order by random()
                limit   1;
                """,
                organisation_id,
            )
            assert another_venue
            another_venue_id = another_venue['venue_id']
            another_space_id = another_venue['space_id']

            await conn.execute(
                """
                update  venue v
                set     organisation_id = $1
                where   v.venue_id = $2;
                """,
                organisation_id,
                another_venue_id,
            )

            if test_case == 'has_such_venue_coupon':
                # create a coupon with the same code for another organisation venue
                await conn.execute(
                    """
                    insert into coupon(venue_id, coupon_code, starts_from, discount_percentage, usage_limit)
                    select  $1, $2, now(), 50, 1;
                    """,
                    another_venue_id,
                    coupon_code,
                )

            if test_case == 'has_such_space_coupon':
                # create a coupon with the same code for another organisation space
                await conn.execute(
                    """
                    insert into coupon(space_id, coupon_code, starts_from, discount_percentage, usage_limit)
                    select  $1, $2, now(), 50, 1;
                    """,
                    another_space_id,
                    coupon_code,
                )

        account = await conn.fetchrow(
            """
            select  a.*, o.organisation_id, r.role_type
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    venue v on o.organisation_id = v.organisation_id
            where   v.venue_id = $1
            and     r.role_type = 'OWNER'::roletype;
            """,
            coupon['venue_id'],
        )
        assert account

        if test_case == 'no_coupon_id_provided':
            coupon_id = None

        return coupon_id, coupon_code, account

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('no_such_coupon', not_raises(Exception)),
            ('no_coupon_code_provided', not_raises(Exception)),
            ('no_coupon_id_provided', not_raises(Exception)),
            ('has_such_venue_coupon', pytest.raises(JsonBadRequest)),
            ('has_such_space_coupon', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_valid_coupon_code_for_editing(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        coupon_id, coupon_code, account = await self._get_test_data(
            conn, test_case
        )

        req = make_mocked_request('POST', '/')
        req['account'] = AccountModel(**account)
        validator = ValidCouponCodeForEditing(request=req)

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        extracted_coupon_id_protocol = ExtractedCouponIdProtocol(
            coupon_id=coupon_id
        )
        validator.input(extracted_coupon_id_protocol)
        assert not validator.is_active()

        _fields = {
            'coupon_code': coupon_code,
        }

        extracted_coupon_editing_fields_protocol = (
            ExtractedCouponEditFieldsProtocol(
                coupon_fields=CouponEditingInputModel(**_fields)
            )
        )
        validator.input(extracted_coupon_editing_fields_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, CouponProtocol)
            assert not result.coupon
