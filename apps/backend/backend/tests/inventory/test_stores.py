"""
backend.tests.inventory.test_stores
"""

import enum
import random
from datetime import datetime, timedelta

import pytest

from backend.apps.base.validators.models import PaginationModel
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingTimeslotsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.validators.models import BookingEditModeModel
from backend.apps.inventory.extractors.protocols import (
    ExtractedInventoryServiceProtocol,
)
from backend.apps.inventory.stores.bulk_linked_space_services import (
    BulkLinkedSpaceServices,
)
from backend.apps.inventory.stores.space_service_balance import (
    SpaceServiceBalance,
)
from backend.apps.label.extractors.protocols import ExtractedLabelIdProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceIdProtocol,
    ExtractedSpaceIdsProtocol,
)
from backend.apps.venue_service.stores.protocols import (
    EnsuredVenueServiceIdProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.base.extractors.protocols import ExtractedPaginationProtocol
from backend.apps.inventory.stores.all_inventory_services import (
    AllInventoryServices,
)
from backend.apps.inventory.stores.protocols import (
    InventoryServicesProtocol,
    SpaceServiceBalanceProtocol,
)
from backend.apps.inventory.models import (
    InventoryServiceModel,
    InventoryServiceUpdateInputModel,
)


@pytest.mark.asyncio
class TestAllInventoryServicesStore:
    @staticmethod
    async def _venue_services_with_space_ids(conn):
        services_with_space_ids = await conn.fetchrow(
            """
            with _venue_services_with_space_ids as (
                select  vs.venue_id
                ,       vs.venue_service_id
                ,       array_remove(
                            array_agg(svs.space_id), null
                        ) as space_ids
                from    venue_service as vs
                left join space_venue_service svs on svs.venue_service_id = vs.venue_service_id
                group by vs.venue_service_id
                order by random()
            )
            select  venue_id
            ,       array_agg(
                        json_build_object(
                            'venue_service_id', venue_service_id,
                            'space_ids', space_ids
                        )
                    ) as venue_services
            from    _venue_services_with_space_ids
            group by venue_id
            limit   1;
            """
        )

        assert services_with_space_ids
        services_with_space_ids = dict(services_with_space_ids)
        assert services_with_space_ids.get('venue_id')
        assert services_with_space_ids.get('venue_services')

        return services_with_space_ids

    @staticmethod
    async def _all_system_service_ids(conn):
        records = await conn.fetch(
            """
            select  system_service_id
            from    system_service;
            """
        )

        system_service_ids = [
            record.get('system_service_id') for record in records
        ]

        assert system_service_ids
        return system_service_ids

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_venue_id', not_raises(Exception)),
            ('invalid_venue_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_inventory_services(
        self,
        db_connected_protocol,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_connected_protocol.connection

        services_with_space_ids = await self._venue_services_with_space_ids(
            conn
        )
        all_system_service_ids = await self._all_system_service_ids(conn)

        store = AllInventoryServices()

        store.input(db_connected_protocol)
        assert not store.is_active()

        venue_id = (
            services_with_space_ids.get('venue_id')
            if test_case == 'valid_venue_id'
            else 999999
        )
        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        extracted_pagination_protocol = ExtractedPaginationProtocol(
            PaginationModel.model_validate({'is_enabled': False})
        )
        store.input(extracted_pagination_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, InventoryServicesProtocol)

            inventory_services = result.inventory_service_records

            assert inventory_services
            assert len(inventory_services) == len(all_system_service_ids)

            space_ids_by_venue_service_ids = {
                service.get('venue_service_id'): service.get('space_ids')
                for service in services_with_space_ids.get('venue_services')
            }

            for inventory_service in inventory_services:
                assert isinstance(inventory_service, InventoryServiceModel)
                assert not inventory_service.is_mandatory

                if inventory_service.venue_service_id is not None:
                    expected_space_ids = space_ids_by_venue_service_ids.get(
                        inventory_service.venue_service_id
                    )
                    actual_space_ids = inventory_service.space_ids
                    assert sorted(expected_space_ids) == sorted(
                        actual_space_ids
                    )
                else:
                    actual_system_service_id = (
                        inventory_service.system_service_id
                    )
                    assert actual_system_service_id in all_system_service_ids


class SpaceServiceBalanceTestCase(enum.Enum):
    INVALID_SPACE_ID = enum.auto()
    REMAINING_SERVICES_IS_BIGGER_THAN_ORDERED = enum.auto()
    REMAINING_SERVICES_IS_EQUAL_TO_ORDERED = enum.auto()


@pytest.mark.asyncio
class TestSpaceServiceBalance:
    @staticmethod
    async def _get_space_id(conn):
        return await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    venue_service vs on v.venue_id = vs.venue_id
            left join booking b on s.space_id = b.space_id
            where   b.booking_id is null
            order by random()
            limit   1;
            """
        )

    def _get_extracted_booking_timeslots_protocol(self):
        tomorrow = datetime.now() + timedelta(days=1)
        tomorrow_replaced = tomorrow.replace(hour=10, minute=0)
        booking_start = f'{tomorrow_replaced:%Y-%m-%d %H:%M}'
        booking_end = (
            f'{(tomorrow_replaced + timedelta(hours=1)):%Y-%m-%d %H:%M}'
        )
        self._booking_start = booking_start
        self._booking_end = booking_end
        return ExtractedBookingTimeslotsProtocol(
            booking_start=booking_start, booking_end=booking_end
        )

    async def _setup_db_state(
        self,
        conn,
        space_id,
        max_inventory,
        used_inventory,
    ):
        await conn.execute(
            """
            truncate table venue_service cascade;
            """
        )

        # add venue_service record
        venue_service = await conn.fetchrow(
            """
            insert into venue_service(
                venue_id, system_service_id, price, vat_rate, is_inventory_enabled,
                is_on_demand, is_enabled, max_inventory, venue_service_order_type
            )
            values(
                (select venue_id from "space" where space_id = $1),
                (
                    select  system_service_id
                    from    system_service
                    where   expect_quantity = true
                    and     is_venue = true
                    order by random()
                    limit   1
                ),
                10.0,
                21,
                true,
                false,
                true,
                $2,
                'PER_ITEM'
            )
            returning *;
            """,
            space_id,
            max_inventory,
        )
        assert venue_service
        self._venue_service = venue_service

        # get random pending booking ID
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_status = 'PENDING'
            and     oi.order_item_type = 'SERVICE'
            order by random()
            limit   1;
            """
        )
        assert booking_id

        # patch booking slots
        booking_start = datetime.strptime(
            self._booking_start, '%Y-%m-%d %H:%M'
        )
        booking_end = datetime.strptime(self._booking_end, '%Y-%m-%d %H:%M')

        booking = await conn.fetchrow(
            """
            update  booking b
            set     slot_start = $1::timestamp at time zone 'Europe/Amsterdam'
            ,       slot_end = $2::timestamp at time zone 'Europe/Amsterdam'
            ,       space_id = $3
            where   b.booking_id = $4
            returning   b.slot_start at time zone 'Europe/Amsterdam' as slot_start
            ,           b.slot_end at time zone 'Europe/Amsterdam' as slot_end;
            """,
            booking_start,
            booking_end,
            space_id,
            booking_id,
        )
        assert booking
        assert booking['slot_start'] == booking_start
        assert booking['slot_end'] == booking_end

        # patch order item
        order_item = await conn.fetchrow(
            """
            update  order_item oi
            set     reference_id = $1
            ,       quantity = $2
            where   oi.booking_id = $3
            and     oi.order_item_type = 'SERVICE'
            returning oi.*;
            """,
            venue_service.get('system_service_id'),
            used_inventory,
            booking_id,
        )
        assert order_item

    @pytest.mark.parametrize(
        'test_case,is_result_expected,max_inventory,used_inventory',
        [
            (SpaceServiceBalanceTestCase.INVALID_SPACE_ID, False, 0, 0),
            (
                SpaceServiceBalanceTestCase.REMAINING_SERVICES_IS_BIGGER_THAN_ORDERED,
                True,
                5,
                1,
            ),
            pytest.param(
                SpaceServiceBalanceTestCase.REMAINING_SERVICES_IS_EQUAL_TO_ORDERED,
                True,
                3,
                3,
                marks=pytest.mark.xfail,
            ),
        ],
    )
    async def test_space_service_balance(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        is_result_expected,
        max_inventory,
        used_inventory,
    ):
        conn = db_protocol_rollback.connection

        store = SpaceServiceBalance()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        # get random space ID without any related bookings
        space_id = (
            await self._get_space_id(conn)
            if test_case != SpaceServiceBalanceTestCase.INVALID_SPACE_ID
            else 999999
        )
        assert space_id

        store.input(ExtractedBookingEditModeProtocol(booking_edit_mode=None))
        assert not store.is_active()

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        extracted_booking_timeslots_protocol = (
            self._get_extracted_booking_timeslots_protocol()
        )
        store.input(extracted_booking_timeslots_protocol)
        assert not store.is_active()

        extracted_pagination_protocol = ExtractedPaginationProtocol(
            pagination=PaginationModel.model_validate(
                {
                    'page': 1,
                    'size': 10,
                }
            )
        )
        store.input(extracted_pagination_protocol)
        assert store.is_active()

        # setup the database state for different test cases
        if test_case != SpaceServiceBalanceTestCase.INVALID_SPACE_ID:
            await self._setup_db_state(
                conn,
                space_id,
                max_inventory,
                used_inventory,
            )

        result = await store.output()
        assert isinstance(result, SpaceServiceBalanceProtocol)
        assert bool(result.space_service_balance_records) == is_result_expected

        if is_result_expected:
            assert result.space_service_balance_records
            assert len(result.space_service_balance_records) == 1
            balance = result.space_service_balance_records[0]

            assert (
                self._venue_service['venue_service_id']
                == balance.venue_service_id
            )
            assert (
                self._venue_service['system_service_id']
                == balance.system_service_id
            )

            assert (
                balance.remaining_inventory == max_inventory - used_inventory
            )

    async def test_space_service_balance_returns_only_enabled_services(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = SpaceServiceBalance()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        # get random space ID with at least one enabled service
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    space_venue_service svs on s.space_id = svs.space_id
            join    venue_service vs on svs.venue_service_id = vs.venue_service_id
            join    venue v on s.venue_id = v.venue_id
            where   (
                        select  count(1)
                        from    venue_service vs2
                        where   vs2.venue_id = v.venue_id
                        and     vs2.is_enabled = true
                    ) > 2;
            """
        )
        assert space_id

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        booking_start = datetime.now().replace(hour=10, minute=0)
        booking_end = booking_start + timedelta(minutes=30)
        extracted_booking_timeslots_protocol = (
            ExtractedBookingTimeslotsProtocol(
                booking_start=f'{booking_start:%Y-%m-%d %H:%M}',
                booking_end=f'{booking_end:%Y-%m-%d %H:%M}',
            )
        )
        store.input(extracted_booking_timeslots_protocol)
        assert not store.is_active()

        store.input(ExtractedBookingEditModeProtocol(booking_edit_mode=None))
        assert not store.is_active()

        extracted_pagination_protocol = ExtractedPaginationProtocol(
            PaginationModel.model_validate({'is_enabled': False})
        )
        store.input(extracted_pagination_protocol)
        assert store.is_active()

        # truncate booking, order and order_item tables
        await conn.execute(
            """
            truncate table booking cascade;
            """
        )

        # get services IDs
        services = await conn.fetch(
            """
            select  vs.venue_service_id
            ,       vs.is_enabled
            from    venue_service vs
            join    venue v on vs.venue_id = v.venue_id
            join    "space" s on v.venue_id = s.venue_id
            where   s.space_id = $1;
            """,
            space_id,
        )
        assert services

        enabled_service_ids = [
            service.get('venue_service_id')
            for service in services
            if service.get('is_enabled') is True
        ]

        # disable one random service
        random_enabled_service_id = random.choice(enabled_service_ids)
        disabled_service_id = await conn.fetchval(
            """
            update  venue_service vs
            set     is_enabled = false
            where   vs.venue_service_id = $1
            and     vs.venue_id = (select venue_id from "space" where space_id = $2)
            returning vs.venue_service_id;
            """,
            random_enabled_service_id,
            space_id,
        )

        enabled_service_ids.remove(disabled_service_id)

        space_service_balance = await store.output()
        balance_services = space_service_balance.space_service_balance_records
        balance_services_ids = [
            service.venue_service_id for service in balance_services
        ]

        assert sorted(enabled_service_ids) == sorted(balance_services_ids)

    async def test_space_service_balance_not_counted_in_booking_edit_mode(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = SpaceServiceBalance()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        # get space booking with services
        booking = await conn.fetchrow(
            """
            select  b.booking_id
            ,       b.booking_start
            ,       b.booking_end
            ,       s.space_id
            ,       vs.max_inventory
            ,       vs.system_service_id
            from    booking b
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on o.order_id = oi.order_id
            join    venue_service vs on oi.reference_id = vs.system_service_id and v.venue_id = vs.venue_id
            where   oi.order_item_type = 'SERVICE'::bookingorderitemtypes
            and     b.booking_status = 'PAID'::bookingstatuses
            and     vs.is_enabled = true
            order by random()
            limit   1;
            """
        )
        assert booking
        booking_id = booking.get('booking_id')
        booking_start = booking.get('booking_start')
        booking_end = booking.get('booking_end')
        space_id = booking.get('space_id')
        max_inventory = booking.get('max_inventory')
        system_service_id = booking.get('system_service_id')

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        extracted_booking_timeslots_protocol = (
            ExtractedBookingTimeslotsProtocol(
                booking_start=f'{booking_start:%Y-%m-%d %H:%M}',
                booking_end=f'{booking_end:%Y-%m-%d %H:%M}',
            )
        )
        store.input(extracted_booking_timeslots_protocol)
        assert not store.is_active()

        store.input(
            ExtractedBookingEditModeProtocol(
                booking_edit_mode=BookingEditModeModel.model_validate(
                    {
                        'booking_id': booking_id,
                    }
                )
            )
        )
        assert not store.is_active()

        extracted_pagination_protocol = ExtractedPaginationProtocol(
            PaginationModel.model_validate({'is_enabled': False})
        )
        store.input(extracted_pagination_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpaceServiceBalanceProtocol)
        assert result.space_service_balance_records

        assert system_service_id in [
            inventory.system_service_id
            for inventory in result.space_service_balance_records
        ]
        for inventory in result.space_service_balance_records:
            if inventory.system_service_id == system_service_id:
                assert inventory.max_inventory == max_inventory


@pytest.mark.asyncio
class TestBulkLinkedSpaceServices:
    INVENTORY_SERVICE = {
        'price': 10.0,
        'vat_rate': 21,
        'description': 'Description',
        'is_enabled': False,
        'is_mandatory': False,
    }

    @staticmethod
    async def _get_ensured_venue_service_id_protocol(conn, test_case):
        if test_case == 'invalid_service_id':
            venue_service_id = 999999
        else:
            venue_service_id = await conn.fetchval(
                """
                select  vs.venue_service_id
                from    venue_service as vs
                join    venue v on v.venue_id = vs.venue_id
                join    "space" s on s.venue_id = v.venue_id
                group by vs.venue_service_id
                having  count(s.space_id) > 3
                order by random()
                limit   1;
                """
            )

        assert venue_service_id
        return EnsuredVenueServiceIdProtocol(venue_service_id=venue_service_id)

    def _get_extracted_inventory_service_protocol(self, test_case):
        service = (
            self.INVENTORY_SERVICE.copy()
            if test_case != 'venue_service_not_present'
            else {}
        )

        if test_case == 'venue_service_is_mandatory':
            service['is_mandatory'] = True

        return ExtractedInventoryServiceProtocol(
            inventory_service_fields=InventoryServiceUpdateInputModel.model_validate(
                service
            )
        )

    @staticmethod
    async def _get_extracted_space_ids_protocol(
        conn, venue_service_id, test_case
    ):
        if test_case == 'invalid_space_ids':
            return ExtractedSpaceIdsProtocol(space_ids=[1, 999999])
        elif test_case == 'space_ids_not_present':
            return ExtractedSpaceIdsProtocol(space_ids=[])

        space_ids = await conn.fetch(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            left join venue_service vs on v.venue_id = vs.venue_id
            where   vs.venue_service_id = $1
            limit   3;
            """,
            venue_service_id,
        )
        space_ids = [space_id.get('space_id') for space_id in space_ids]
        return ExtractedSpaceIdsProtocol(space_ids=space_ids)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('all_valid', not_raises(Exception)),
            ('venue_service_is_mandatory', not_raises(Exception)),
            ('venue_service_not_present', not_raises(Exception)),
            ('space_ids_not_present', not_raises(Exception)),
            ('invalid_space_ids', pytest.raises(NotFoundError)),
            ('invalid_service_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_linked_space_services(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = BulkLinkedSpaceServices()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_inventory_service_protocol = (
            self._get_extracted_inventory_service_protocol(test_case)
        )
        store.input(extracted_inventory_service_protocol)
        assert not store.is_active()

        ensured_venue_service_id_protocol = (
            await self._get_ensured_venue_service_id_protocol(conn, test_case)
        )
        store.input(ensured_venue_service_id_protocol)
        assert not store.is_active()

        extracted_space_ids_protocol = (
            await self._get_extracted_space_ids_protocol(
                conn,
                ensured_venue_service_id_protocol.venue_service_id,
                test_case,
            )
        )
        store.input(extracted_space_ids_protocol)
        assert not store.is_active()

        extracted_label_id_protocol = ExtractedLabelIdProtocol(label_id=1)
        store.input(extracted_label_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, InventoryServicesProtocol)
            assert result.inventory_service_records

            for service in result.inventory_service_records:
                assert bool(service.is_mandatory) == (
                    test_case == 'venue_service_is_mandatory'
                )
