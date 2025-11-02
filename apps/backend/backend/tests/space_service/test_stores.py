"""
backend.tests.space_service.test_stores
"""

import pytest

from buildpg import V

from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.space_service.extractors.protocols import (
    ExtractedSpaceServicesToCreateProtocol,
    ExtractedSpaceServicesToUpdateProtocol,
)
from backend.apps.space_service.validators.models import (
    SpaceServicesCreateModel,
    SpaceServicesUpdateModel,
)
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServicesToDeleteIdsProtocol,
)
from backend.apps.space_service.stores.all_available_space_services import (
    AllAvailableSpaceServices,
)
from backend.apps.space_service.stores.all_space_services import (
    AllSpaceServices,
)
from backend.apps.space_service.stores.bulk_created_space_services import (
    BulkCreatedSpaceServices,
    VenueServicesToAllSpacesActivator,
    VenueServicesToSingleSpaceActivator,
)
from backend.apps.space_service.stores.bulk_created_space_services_ import (
    BulkCreatedSpaceServices_,
)
from backend.apps.space_service.stores.bulk_deleted_space_services import (
    BulkDeletedSpaceServices,
)
from backend.apps.space_service.stores.bulk_updated_space_services import (
    BulkUpdatedSpaceServices,
)
from backend.apps.space_service.stores.protocols import (
    SpaceServicesProtocol,
    AvailableSpaceServicesProtocol,
    BulkDeletedSpaceServicesProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_service.models import VenueServiceModel
from backend.apps.venue_service.stores.protocols import VenueServicesProtocol
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import NotFoundError


@pytest.mark.asyncio
class TestBulkCreatedSpaceServices_:
    _fields = {
        'price': 25.0 or None,
        'vat_rate': 21,
        'is_inventory_enabled': False,
        'max_inventory': 5,
        'is_on_demand': False,
        'is_present_in_space': False,
    }

    @staticmethod
    async def _get_space_and_service_ids(conn):
        result = await conn.fetchrow(
            """
            select  svs.space_id, ss.system_service_id
            from    space_venue_service svs
            join    "space" s on svs.space_id = s.space_id
            join    venue_service vs on svs.venue_service_id = vs.venue_service_id
            join    system_service ss on vs.system_service_id = ss.system_service_id
            where   ss.is_space is true
            order by random()
            limit   1;
            """
        )
        assert result
        space_id = result.get('space_id')
        assert space_id
        system_service_id = result.get('system_service_id')
        assert system_service_id
        return space_id, system_service_id

    def _get_extracted_space_services_protocol(
        self, system_service_id, is_price_null, is_empty_list
    ):
        if is_empty_list:
            return ExtractedSpaceServicesToCreateProtocol(
                space_service_fields=[]
            )

        fields = self._fields.copy()

        if is_price_null:
            fields['price'] = None
            fields['vat_rate'] = None

        fields['system_service_id'] = system_service_id

        return ExtractedSpaceServicesToCreateProtocol(
            space_service_fields=[SpaceServicesCreateModel(**fields)]
        )

    @pytest.mark.parametrize(
        'is_space_id_valid,is_service_id_valid,is_empty_list,expected_error,is_price_null,has_null_boolean',
        [
            # All valid
            (True, True, False, not_raises(NotFoundError), False, False),
            # With valid space ID but service price is not provided (free of charge)
            (True, True, False, not_raises(NotFoundError), True, False),
            # With invalid space ID
            (False, True, False, pytest.raises(NotFoundError), False, False),
            # With invalid system_service ID
            (True, False, False, pytest.raises(NotFoundError), False, False),
            # With empty list
            (True, True, True, not_raises(NotFoundError), False, False),
            # Test sql auto-fallback to False (is_inventory_allowed, is_enabled, is_on_demand)
            (True, True, False, not_raises(NotFoundError), False, True),
        ],
    )
    async def test_bulk_created_space_services_(
        self,
        db_protocol_rollback,  # conftest fixture
        is_space_id_valid,
        expected_error,
        is_service_id_valid,
        is_price_null,
        is_empty_list,
        has_null_boolean,
    ):
        conn = db_protocol_rollback.connection

        store = BulkCreatedSpaceServices_()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        space_id, system_service_id = await self._get_space_and_service_ids(
            conn
        )

        if not is_space_id_valid:
            space_id = 999999

        if not is_service_id_valid:
            system_service_id = 999999

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        extracted_space_fields_protocol = (
            self._get_extracted_space_services_protocol(
                system_service_id, is_price_null, is_empty_list
            )
        )

        if has_null_boolean:
            # delete the venue service if exists
            await conn.execute(
                """
                delete from venue_service
                where venue_id = (select venue_id from "space" where space_id = $1)
                and system_service_id = $2;
                """,
                space_id,
                system_service_id,
            )

            service = extracted_space_fields_protocol.space_service_fields[0]
            service.is_on_demand = None
            service.is_inventory_enabled = None

        store.input(extracted_space_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, SpaceServicesProtocol)
            assert bool(result.space_services) != is_empty_list

            if has_null_boolean:
                service = result.space_services[0]
                assert service.is_inventory_enabled is False
                assert service.is_on_demand is False
                assert service.is_enabled


@pytest.mark.asyncio
class TestBulkCreatedSpaceServices:
    _fields = {
        'price': 25.0 or None,
        'vat_rate': 21,
        'is_inventory_enabled': False,
        'is_enabled': False,
        'max_inventory': 5,
        'is_on_demand': False,
        'is_present_in_space': False,
    }

    @staticmethod
    async def _get_space_venue_and_service_ids(db_protocol_rollback):
        conn = db_protocol_rollback.connection

        result = await conn.fetchrow(
            """
            select  s.space_id, v.venue_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            left join space_venue_service svs on s.space_id = svs.space_id
            where   svs.space_id is null
            order by random()
            limit   1;
            """
        )
        assert result
        space_id = result.get('space_id')
        assert space_id
        venue_id = result.get('venue_id')
        assert venue_id

        system_service_id = await conn.fetchval(
            """
            select  ss.system_service_id
            from    system_service ss
            where   ss.is_space is true
            order by random()
            limit   1;
            """
        )
        assert system_service_id
        return space_id, venue_id, system_service_id

    def _get_extracted_space_services_protocol(
        self, system_service_id, is_price_null, is_empty_list
    ):
        if is_empty_list:
            return ExtractedSpaceServicesToCreateProtocol(
                space_service_fields=[]
            )

        fields = self._fields.copy()

        if is_price_null:
            fields['price'] = None
            fields['vat_rate'] = None

        fields['system_service_id'] = system_service_id

        return ExtractedSpaceServicesToCreateProtocol(
            space_service_fields=[SpaceServicesCreateModel(**fields)]
        )

    @pytest.mark.parametrize(
        'is_space_id_valid,is_venue_id_valid,is_service_id_valid,is_empty_list,expected_error,is_price_null',
        [
            # All valid
            (True, True, True, False, not_raises(NotFoundError), False),
            # With valid space ID but service price is not provided (free of charge)
            (True, True, True, False, not_raises(NotFoundError), True),
            # With invalid venue ID
            (True, False, True, False, pytest.raises(NotFoundError), False),
            # With invalid system_service ID
            (True, True, False, False, pytest.raises(NotFoundError), False),
            # With empty services list
            (True, True, True, True, not_raises(NotFoundError), False),
        ],
    )
    async def test_bulk_created_space_services(
        self,
        db_protocol_rollback,  # conftest fixture
        is_space_id_valid,
        is_venue_id_valid,
        expected_error,
        is_service_id_valid,
        is_price_null,
        is_empty_list,
    ):
        store = BulkCreatedSpaceServices()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        (
            space_id,
            venue_id,
            system_service_id,
        ) = await self._get_space_venue_and_service_ids(db_protocol_rollback)

        if not is_space_id_valid:
            space_id = 999999

        if not is_venue_id_valid:
            venue_id = 999999

        if not is_service_id_valid:
            system_service_id = 999999

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        extracted_space_fields_protocol = (
            self._get_extracted_space_services_protocol(
                system_service_id, is_price_null, is_empty_list
            )
        )
        store.input(extracted_space_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, SpaceServicesProtocol)
            assert bool(result.space_services) != is_empty_list


@pytest.mark.asyncio
class TestAllAvailableSpaceServices:
    @staticmethod
    async def _get_extracted_venue_id_protocol(conn, test_case):
        if test_case == 'invalid_venue_id':
            venue_id = 999999
        else:
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    venue_service vs on vs.venue_id = v.venue_id
                limit   1;
                """
            )
            assert venue_id

        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_venue_id', not_raises(Exception)),
            ('invalid_venue_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_available_space_services(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = AllAvailableSpaceServices()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_id_protocol = (
            await self._get_extracted_venue_id_protocol(conn, test_case)
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, AvailableSpaceServicesProtocol)
            assert result.space_services
            for service in result.space_services:
                assert not service.is_mandatory


@pytest.mark.asyncio
class TestAllSpaceServices:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn):
        space_id = await conn.fetchval(
            """
            select  svs.space_id
            from    space_venue_service svs
            join    venue_service vs on svs.venue_service_id = vs.venue_service_id
            where   vs.price > 0
            limit   1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_extracted_space_id_without_services_protocol(conn):
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            left join space_venue_service svs on s.space_id = svs.space_id
            where   svs.space_id is null
            order by random()
            limit   1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('original_service_prices', not_raises(Exception)),
            ('service_prices_with_service_fee', not_raises(Exception)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_space_services(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        is_service_fee_included = (
            test_case == 'service_prices_with_service_fee'
        )
        store = AllSpaceServices(
            only_advertised_prices=is_service_fee_included
        )

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_id_protocol = (
            ExtractedSpaceIdProtocol(space_id=999999)
            if test_case == 'invalid_space_id'
            else await self._get_extracted_space_id_protocol(conn)
        )

        store.input(extracted_space_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceServicesProtocol)
            assert result.space_services

            # check the prices
            first_space_service = result.space_services[0]
            space_id = first_space_service.space_id
            venue_service_id = first_space_service.venue_service_id
            space_service_price = first_space_service.price
            expected_space_service_price = await conn.fetchval(
                """
                select  case when $3::bool is false then vs.price
                        else vs.price::float * (100 + o.service_fee::float) / 100 end space_price
                from    venue_service vs
                join    space_venue_service svs on vs.venue_service_id = svs.venue_service_id
                join    venue v on vs.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                where   svs.space_id = $1
                and     svs.venue_service_id = $2;
                """,
                space_id,
                venue_service_id,
                is_service_fee_included,
            )
            assert expected_space_service_price is not None
            assert space_service_price == expected_space_service_price
            assert not first_space_service.is_mandatory

    async def test_output_success_empty_list(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = AllSpaceServices()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_without_services_protocol(conn)
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SpaceServicesProtocol)
        assert not result.space_services


@pytest.mark.asyncio
class TestBulkUpdatedSpaceServices:
    _input = {
        'price': 15.00,
        'vat_rate': 21,
        'is_inventory_enabled': True,
        'is_enabled': True,
        'max_inventory': 5,
        'is_present_in_space': True,
    }

    @staticmethod
    async def _get_space_and_service_ids(db_protocol_rollback):
        conn = db_protocol_rollback.connection

        space_venue_service = await conn.fetchrow(
            """
            select  svs.*, vs.venue_id
            from    space_venue_service svs
            join    venue_service vs on svs.venue_service_id = vs.venue_service_id
            order by random()
            limit   1;
            """
        )
        assert space_venue_service
        space_id = space_venue_service.get('space_id')
        assert space_id
        venue_service_id = space_venue_service.get('venue_service_id')
        assert venue_service_id
        return space_id, venue_service_id

    @staticmethod
    def _get_extracted_space_id_protocol(space_id):
        return ExtractedSpaceIdProtocol(space_id=space_id)

    def _get_extracted_space_services_to_update_protocol(
        self, venue_service_id
    ):
        fields = self._input.copy()
        fields['venue_service_id'] = venue_service_id

        return ExtractedSpaceServicesToUpdateProtocol(
            space_service_fields=[SpaceServicesUpdateModel(**fields)]
        )

    @pytest.mark.parametrize(
        'is_fake_space_id,is_fake_venue_service_id,expected_error',
        [
            # All valid
            (False, False, not_raises(NotFoundError)),
            # Space ID is not valid
            (True, False, pytest.raises(NotFoundError)),
            # Venue service ID is not valid
            (False, True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_updated_space_services(
        self,
        db_protocol_rollback,  # conftest fixture
        is_fake_space_id,
        is_fake_venue_service_id,
        expected_error,
    ):
        bulk_updated_space_services = BulkUpdatedSpaceServices()

        bulk_updated_space_services.input(db_protocol_rollback)
        assert not bulk_updated_space_services.is_active()

        space_id, venue_service_id = await self._get_space_and_service_ids(
            db_protocol_rollback
        )

        if is_fake_space_id:
            space_id = 999999

        if is_fake_venue_service_id:
            venue_service_id = 999999

        extracted_space_id_protocol = self._get_extracted_space_id_protocol(
            space_id
        )
        bulk_updated_space_services.input(extracted_space_id_protocol)
        assert not bulk_updated_space_services.is_active()

        extracted_space_services_to_update_protocol = (
            self._get_extracted_space_services_to_update_protocol(
                venue_service_id
            )
        )
        bulk_updated_space_services.input(
            extracted_space_services_to_update_protocol
        )
        assert bulk_updated_space_services.is_active()

        with expected_error:
            result = await bulk_updated_space_services.output()

            assert isinstance(result, SpaceServicesProtocol)
            assert result.space_services


@pytest.mark.asyncio
class TestBulkDeletedSpaceServices:
    @staticmethod
    async def _get_extracted_venue_services_to_delete_protocol(
        db_protocol_rollback, is_fake, is_empty
    ):
        if is_fake:
            return ExtractedVenueServicesToDeleteIdsProtocol(
                venue_services_to_delete_ids=[999999]
            )

        if is_empty:
            return ExtractedVenueServicesToDeleteIdsProtocol(
                venue_services_to_delete_ids=[]
            )

        conn = db_protocol_rollback.connection
        venue_service_id = await conn.fetchval(
            """
            select  svs.venue_service_id
            from    space_venue_service svs
            order by random()
            limit   1;
            """
        )
        assert venue_service_id

        return ExtractedVenueServicesToDeleteIdsProtocol(
            venue_services_to_delete_ids=[venue_service_id]
        )

    @pytest.mark.parametrize(
        'is_fake_id,is_empty,expected_error',
        [
            # Valid ID and protocol is not empty
            (False, False, not_raises(NotFoundError)),
            # Invalid venue service ID
            (True, False, pytest.raises(NotFoundError)),
            # Valid ID and Empty extracted protocol
            (False, True, not_raises(NotFoundError)),
        ],
    )
    async def test_bulk_deleted_space_services(
        self, db_protocol_rollback, is_empty, is_fake_id, expected_error
    ):
        store = BulkDeletedSpaceServices()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_services_to_delete_ids_protocol = (
            await self._get_extracted_venue_services_to_delete_protocol(
                db_protocol_rollback, is_fake_id, is_empty
            )
        )
        store.input(extracted_venue_services_to_delete_ids_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, BulkDeletedSpaceServicesProtocol)
            assert result.are_deleted != is_empty


@pytest.mark.asyncio
class TestVenueServicesToAllSpacesActivator:
    @staticmethod
    async def _get_venue_services_protocol(conn, test_case):
        if test_case in (
            'add_new_venue_service_venue_has_no_spaces',
            'no_venue_services_added',
        ):
            where_clause = V('s.space_id').is_(V('null'))
        else:
            where_clause = V('s.space_id').is_not(V('null'))

        added_venue_services_list = []

        # get venue ID and venue service IDs
        venue_id = await conn.fetchval_b(
            """
            select  v.venue_id
            from    venue v
            join    venue_service vs on v.venue_id = vs.venue_id
            left join    "space" s on v.venue_id = s.venue_id
            where   :where
            order by random()
            limit   1;
            """,
            where=where_clause,
        )
        assert venue_id

        if test_case != 'no_venue_services_added':
            # add new venue service
            new_venue_service = await conn.fetchrow(
                """
                with inserted_new_venue_service as (
                    insert into venue_service(
                        venue_id, system_service_id, price, vat_rate, is_inventory_enabled, is_on_demand, is_enabled,
                        max_inventory, venue_service_order_type
                    )
                    select  $1,
                            ss.system_service_id,
                            5.0,
                            21,
                            true,
                            ss.allow_on_demand,
                            true,
                            case when ss.is_inventory_allowed then 5 else 0 end,
                            ss.order_type::text::orderitemtypes
                    from    system_service ss
                    where   ss.is_venue
                    and     system_service_id not in (
                                select  vs.system_service_id
                                from    venue_service vs
                                join    venue v on vs.venue_id = v.venue_id
                                where   v.venue_id = $1
                            )
                    returning *
                )
                select  vs.venue_id
                ,       vs.venue_service_id
                ,       vs.system_service_id
                ,       vs.price
                ,       vs.vat_rate
                ,       vs.description
                ,       vs.is_inventory_enabled
                ,       vs.is_on_demand
                ,       vs.is_mandatory
                ,       vs.is_enabled
                ,       vs.max_inventory
                ,       vs.venue_service_order_type
                ,       ss.is_inventory_allowed
                ,       ss.is_vendor_manageable
                ,       ss.is_venue
                ,       ss.is_always_on_demand
                ,       ss.allow_on_demand
                ,       ss.expect_quantity
                ,       ss.is_space
                ,       ss.system_service_name
                ,       ss.system_service_type
                ,       ss.order_type
                from    inserted_new_venue_service vs
                join    system_service ss on vs.system_service_id = ss.system_service_id;
                """,
                venue_id,
            )
            assert new_venue_service
            added_venue_services_list.append(
                VenueServiceModel(**new_venue_service)
            )

        return (
            VenueServicesProtocol(venue_services=added_venue_services_list),
            venue_id,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'add_new_venue_service_venue_has_spaces',
            'add_new_venue_service_venue_has_no_spaces',
            'no_venue_services_added',
        ],
    )
    async def test_venue_services_to_all_spaces_activator(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = VenueServicesToAllSpacesActivator()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        (
            venue_services_protocol,
            venue_id,
        ) = await self._get_venue_services_protocol(conn, test_case)
        store.input(venue_services_protocol)
        assert store.is_active()

        venue_service_id = (
            venue_services_protocol.venue_services[0].venue_service_id
            if venue_services_protocol.venue_services
            else 0
        )

        # ensure venue spaces have no new service added yet
        space_services = await conn.fetch(
            """
            select  svs.venue_service_id
            from    space_venue_service svs
            join    venue_service vs on svs.venue_service_id = vs.venue_service_id
            join    venue v on vs.venue_id = v.venue_id
            where   v.venue_id = $1
            and     svs.venue_service_id = $2;
            """,
            venue_id,
            venue_service_id,
        )
        assert not space_services

        has_result = test_case not in (
            'add_new_venue_service_venue_has_no_spaces',
            'no_venue_services_added',
        )

        result = await store.output()

        assert isinstance(result, SpaceServicesProtocol)
        assert bool(result.space_services) == has_result

        # check the new venue service was added to all venue spaces as a space service

        # get spaces number
        spaces_number = await conn.fetchval(
            """
            select  count(1)
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            where   v.venue_id = $1;
            """,
            venue_id,
        )
        assert bool(spaces_number) == has_result

        space_services = await conn.fetch(
            """
            select  svs.venue_service_id
            from    space_venue_service svs
            join    venue_service vs on svs.venue_service_id = vs.venue_service_id
            join    venue v on vs.venue_id = v.venue_id
            where   v.venue_id = $1
            and     svs.venue_service_id = $2;
            """,
            venue_id,
            venue_service_id,
        )
        assert bool(space_services) == has_result
        assert len(space_services) == spaces_number


@pytest.mark.asyncio
class TestVenueServicesToSingleSpaceActivator:
    @staticmethod
    async def _get_space_protocol(conn, test_case):
        if test_case == 'venue_services_added_to_the_new_space':
            # get space of the venue which has venue services
            where_clause = V('vs.venue_id').is_not(V('null'))
        else:
            where_clause = V('vs.venue_id').is_(V('null'))
            await truncate_table(conn, 'venue_service', is_cascade=True)

        # get random space
        space = await conn.fetchrow_b(
            """
            select  s.*
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            left join venue_service vs on v.venue_id = vs.venue_id
            where   :where
            order by random()
            limit   1;
            """,
            where=where_clause,
        )
        assert space

        return SpaceProtocol(space=SpaceModel(**space))

    @pytest.mark.parametrize(
        'test_case',
        [
            'venue_services_added_to_the_new_space',
            'venue_has_no_venue_services',
        ],
    )
    async def test_venue_services_to_single_space_activator(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = VenueServicesToSingleSpaceActivator()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        created_space_protocol = await self._get_space_protocol(
            conn, test_case
        )
        store.input(created_space_protocol)
        assert store.is_active()

        # get list of venue services
        space_id = created_space_protocol.space.space_id
        venue_services = await conn.fetch(
            """
            select  vs.venue_service_id
            from    venue_service vs
            join    venue v on vs.venue_id = v.venue_id
            join    "space" s on v.venue_id = s.venue_id
            join    system_service ss on vs.system_service_id = ss.system_service_id
            where   s.space_id = $1
            and     ss.is_venue is true;  -- only venue level services must be added to space
            """,
            space_id,
        )
        assert bool(venue_services) == (
            test_case != 'venue_has_no_venue_services'
        )

        # check space has no venue services added yet
        await truncate_table(conn, 'space_venue_service')

        result = await store.output()

        assert isinstance(result, SpaceServicesProtocol)
        assert bool(result.space_services) == (
            test_case != 'venue_has_no_venue_services'
        )

        # check space now has venue services added
        space_services = await conn.fetch(
            """
            select  svs.venue_service_id
            from    space_venue_service svs
            where   svs.space_id = $1;
            """,
            space_id,
        )
        space_venue_service_ids = [
            space_service['venue_service_id']
            for space_service in space_services
        ]

        assert len(venue_services) == len(space_services)
        for venue_service in venue_services:
            assert venue_service['venue_service_id'] in space_venue_service_ids
