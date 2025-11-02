"""
backend.tests.inventory.test_resolvers
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestInventoryServicesQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/inventory/queries/get_inventory_services.gql'

    @pytest.mark.parametrize('is_pagination_enabled', [False, True])
    async def test_inventory_services_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        is_pagination_enabled,
    ):
        conn = db_protocol_rollback.connection

        account_with_venue = await conn.fetchrow(
            '''
            select  v.venue_id
            ,       a.*
            from    venue as v
            join    organisation as o on o.organisation_id = v.organisation_id
            join    account_organisation_role as aor on aor.organisation_id = o.organisation_id
            join    account as a on a.account_id = aor.account_id
            order   by random()
            limit   1;
            '''
        )
        assert account_with_venue
        venue_id = account_with_venue['venue_id']
        account = AccountModel(**account_with_venue)

        system_services_count = await conn.fetchval(
            """
            select count(system_service_id) from system_service;
            """
        )
        assert system_services_count

        ttftt_engine_context['req']['account'] = AccountModel.model_validate(
            account
        )

        pagination = (
            {
                'page': 1,
                'size': 5,
            }
            if is_pagination_enabled
            else {}
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'venue_id': venue_id, 'pagination': pagination},
        )

        assert result.get('errors') is None

        inventory_service_records = result.get('data').get(
            'inventory_services'
        )
        assert (
            len(inventory_service_records) == pagination['size']
            if is_pagination_enabled
            else system_services_count
        )

        for record in inventory_service_records:
            assert record.get('system_service_id')
            assert 'system_service_name' in record
            assert 'venue_service_id' in record
            assert 'max_inventory' in record
            assert 'system_service_id' in record
            assert not record.get('is_mandatory')
            assert record.get('is_venue') is not None
            assert record.get('is_space') is not None

            related_spaces = record.get('related_spaces')
            assert isinstance(related_spaces, list)


@pytest.mark.asyncio
class TestSpaceServiceBalanceQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/inventory/queries/space_service_balance.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_no_pagination',
            'has_pagination',
            'has_booking_edit_mode',
        ],
    )
    async def test_space_service_balance_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # get random space ID (space with booked services)
        space = await conn.fetchrow(
            """
            select  s.space_id
            ,       to_char(b.slot_start at time zone get_timezone(), 'YYYY-MM-DD HH24:MI') as slot_start
            ,       to_char(b.slot_end at time zone get_timezone(), 'YYYY-MM-DD HH24:MI') as slot_end
            ,       b.booking_id
            from    "space" s
            join    booking b on s.space_id = b.space_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    venue v on s.venue_id = v.venue_id
            join    venue_service vs on v.venue_id = vs.venue_id
            where   b.booking_status = 'PAID'::bookingstatuses
            and     oi.order_item_type = 'SERVICE'
            order by random()
            limit   1;
            """
        )
        assert space
        space_id = space['space_id']
        booking_start = space['slot_start']
        booking_end = space['slot_end']
        booking_id = space['booking_id']

        pagination = (
            {
                'page': 1,
                'size': 1,
            }
            if test_case == 'has_pagination'
            else {}
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'space_id': space_id,
                'booking_start': booking_start,
                'booking_end': booking_end,
                'pagination': pagination,
                'booking_edit_mode': {
                    'booking_id': booking_id,
                }
                if test_case == 'has_booking_edit_mode'
                else None,
            },
        )

        assert result.get('errors') is None

        space_service_balance_records = result['data']['space_service_balance']

        # check pagination
        if test_case == 'has_pagination':
            assert len(space_service_balance_records) == pagination['size']

        for record in space_service_balance_records:
            assert 'venue_service' in record
            assert 'remaining_inventory' in record

            venue_service = record.get('venue_service')
            assert venue_service

            assert 'system_service_id' in venue_service
            assert 'max_inventory' in venue_service
            assert not venue_service['is_mandatory']
