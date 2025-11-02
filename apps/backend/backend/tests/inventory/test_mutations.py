"""
backend.tests.inventory.test_mutations
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestInventoryBulkSpacesLinkingMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/inventory/queries/inventory_bulk_spaces_linking.gql'

    @staticmethod
    async def _get_venue_id(conn, account_id):
        return await conn.fetchval(
            """
            select  v.venue_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            where   a.account_id = $1
            order by random()
            limit   1;
            """,
            account_id,
        )

    @staticmethod
    async def _get_system_service_id(conn):
        return await conn.fetchval(
            """
            select  system_service_id
            from    system_service
            order   by random()
            limit   1;
            """
        )

    @staticmethod
    async def _get_space_ids(conn, venue_id):
        space_ids = await conn.fetch(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            where   v.venue_id = $1;
            """,
            venue_id,
        )
        return [space_id['space_id'] for space_id in space_ids]

    @pytest.mark.asyncio
    async def test_mutation_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        get_vendor,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = get_vendor

        venue_id = await self._get_venue_id(conn, get_vendor.account_id)
        system_service_id = await self._get_system_service_id(conn)
        space_ids = await self._get_space_ids(conn, venue_id)

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'venue_id': venue_id,
                'system_service_id': system_service_id,
                'label_id': 1,
                'space_ids': space_ids,
                'inventory_service': {
                    'price': 100.0,
                    'vat_rate': 9,
                    'is_enabled': True,
                    'is_inventory_enabled': True,
                    'is_mandatory': True,
                },
            },
        )

        assert result.get('errors') is None
        assert result['data']['inventory_bulk_spaces_linking']
        for service in result['data']['inventory_bulk_spaces_linking']:
            assert service['is_mandatory']
            assert service['is_enabled']
            assert service['is_inventory_enabled']
            assert service['price'] == 100.0
            assert service['vat_rate'] == 9
            assert service['is_venue'] is not None
            assert service['is_space'] is not None
