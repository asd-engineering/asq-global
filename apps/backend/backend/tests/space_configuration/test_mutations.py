"""
backend.tests.space_configuration.test_mutations
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestSpaceConfigurationsMutations:
    @pytest.mark.parametrize(
        'is_equal,expected_error,',
        [
            # valid space configurations fields
            (True, not_raises(TypeError)),
        ],
    )
    async def test_root_mutation(
        self,
        is_equal,
        expected_error,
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
            assert owner_with_space is not None
            owner_with_space = dict(owner_with_space)
            space_id = owner_with_space.pop('space_id')
            assert space_id

            # delete space configurations if exist
            await conn.fetchval(
                """
                delete from space_configuration
                where space_id = $1;
                """,
                space_id,
            )

            # ensure the space has no configurations
            initial_space_configurations_number = await conn.fetchval(
                """
                select count(1) from space_configuration where space_id = $1;
                """,
                space_id,
            )
            assert not initial_space_configurations_number

        query = (
            'mutation { '
            '   bulk_create_space_configurations('
            f'       space_id: {space_id} '
            '       objects: ['
            '           {'
            '               configuration_id: 1'
            '                is_default: true'
            '                configuration_price: 20.0'
            '                min_guests: 5'
            '                max_guests: 10'
            '           }'
            '       ]'
            ') { configuration_type configuration_id } }'
        )

        # set up request object with account record
        req = ttftt_engine_context['req']
        req['account'] = AccountModel(**owner_with_space)
        ttftt_engine_context['req'] = req

        # add new space configurations
        with expected_error:
            result = await ttftt_engine.execute(
                query,
                context=ttftt_engine_context,
            )

            async with pool.acquire() as conn:
                # check the new number of configurations changed (DB commit was successful)
                new_space_configurations_number = await conn.fetchval(
                    """
                    select count(1) from space_configuration where space_id = $1;
                    """,
                    space_id,
                )
                assert (
                    initial_space_configurations_number
                    != new_space_configurations_number
                ) == is_equal
                assert (
                    new_space_configurations_number
                    == initial_space_configurations_number + 1
                ) == is_equal

                # check the inserted data is correct
                space_configurations = result['data'][
                    'bulk_create_space_configurations'
                ]
                space_configuration_id = space_configurations[0][
                    'configuration_id'
                ]

                assert bool(space_configuration_id) == is_equal
                assert isinstance(space_configurations, list) == is_equal
