"""
backend.tests.test_space_service_mutations
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestSpaceServiceMutations:
    @pytest.mark.parametrize(
        'system_service_id,expected_error,is_equal,expected_len,is_fake_space',
        [
            # Valid space service fields
            (5, not_raises(TypeError), True, 1, False),
            # Invalid space service fields - wrong system service ID
            (999999, pytest.raises(TypeError), True, 1, False),
            # Invalid space ID
            (5, pytest.raises(TypeError), True, 1, True),
        ],
    )
    async def test_bulk_create_space_services(
        self,
        system_service_id,
        expected_error,
        is_equal,
        expected_len,
        is_fake_space,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
    ):
        pool = db_connected_protocol.connection

        async with pool.acquire() as conn:
            # get owner account
            owner_with_space = await conn.fetchrow(
                """
                select  a.*, s.space_id
                from    account a
                join    account_organisation_role aor using(account_id)
                join    organisation o using(organisation_id)
                join    venue v using(organisation_id)
                join    "space" s using(venue_id)
                limit   1;
                """
            )

            owner_with_space = dict(owner_with_space)
            space_id = owner_with_space.pop('space_id')

            # delete space services if exist
            await conn.fetchval(
                """
                delete from space_venue_service
                where space_id = $1;
                """,
                space_id,
            )

            # ensure the space has no services
            initial_space_services_number = await conn.fetchval(
                """
                select count(1) from space_venue_service where space_id = $1;
                """,
                space_id,
            )
            assert not initial_space_services_number

        if is_fake_space:
            space_id = 999999

        # add new space services
        with expected_error:
            query = (
                'mutation { '
                '   bulk_create_space_services('
                '       objects: ['
                '           {'
                '               price: 25.0'
                '               vat_rate: 21'
                '               description: "Description"'
                '               is_inventory_enabled: false'
                '               is_enabled: false'
                '               max_inventory: 5'
                f'              system_service_id: {system_service_id}'
                '               is_on_demand: false'
                '               is_present_in_space: false'
                '           }'
                '       ] '
                f'       space_id: {space_id} label_id: 1) '
                '{ venue_service_id system_service_id label_id  } '
                '}'
            )

            # set up request object with account record
            req = ttftt_engine_context['req']
            req['account'] = AccountModel(**owner_with_space)
            ttftt_engine_context['req'] = req

            result = await ttftt_engine.execute(
                query,
                context=ttftt_engine_context,
            )

            async with pool.acquire() as conn:
                # check the new number of configurations changed (DB commit was successful)
                new_space_services_number = await conn.fetchval(
                    """
                    select count(1) from space_venue_service where space_id = $1;
                    """,
                    space_id,
                )

            # check the inserted data is correct
            space_services = result['data']['bulk_create_space_services']
            space_service = space_services[0]
            assert space_service['venue_service_id']
            assert space_service['system_service_id']

            assert (
                initial_space_services_number != new_space_services_number
            ) == is_equal
            assert new_space_services_number == expected_len
