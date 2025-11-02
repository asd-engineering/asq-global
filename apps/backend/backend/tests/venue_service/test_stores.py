"""
backend.tests.venue_service.test_stores
"""

import pytest

from backend.apps.system_service.extractors.protocols import (
    ExtractedSystemServiceIdProtocol,
)
from backend.apps.system_service.types import OrderItemTypes
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServiceIdProtocol,
    ExtractedVenueServicesToCreateProtocol,
    ExtractedVenueServicesToUpdateProtocol,
    ExtractedVenueServicesToDeleteIdsProtocol,
)
from backend.apps.venue_service.models import VenueServiceModel
from backend.apps.venue_service.stores.all_venue_services import (
    AllVenueServices,
)
from backend.apps.venue_service.stores.bulk_created_venue_services import (
    BulkCreatedVenueServices,
)
from backend.apps.venue_service.stores.bulk_deleted_venue_services import (
    BulkDeletedVenueServices,
)
from backend.apps.venue_service.stores.bulk_updated_venue_services import (
    BulkUpdatedVenueServices,
)
from backend.apps.venue_service.stores.ensured_venue_service_id import (
    EnsuredVenueServiceId,
)
from backend.apps.venue_service.stores.protocols import (
    VenueServiceProtocol,
    VenueServicesProtocol,
    BulkDeletedVenueServicesProtocol,
    EnsuredVenueServiceIdProtocol,
)
from backend.apps.venue_service.stores.specific_venue_service import (
    SpecificVenueService,
)
from backend.apps.venue_service.validators.models import (
    VenueServiceInputModel,
    VenueServiceUpdateInputModel,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


@pytest.mark.asyncio
class TestSpecificVenueService:
    @staticmethod
    async def _get_venue_service_id_protocol(conn, test_case):
        if test_case == 'invalid_venue_service_id':
            venue_service_id = 999999
        else:
            venue_service_id = await conn.fetchval(
                """
                select  vs.venue_service_id
                from    venue_service as vs
                order by random()
                limit   1;
                """
            )
            assert venue_service_id
        return ExtractedVenueServiceIdProtocol(
            venue_service_id=venue_service_id
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'valid_venue_service_id',
                not_raises(Exception),
            ),
            (
                'invalid_venue_service_id',
                pytest.raises(NotFoundError),
            ),
        ],
    )
    async def test_specific_venue_service(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificVenueService()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        venue_service_id_protocol = await self._get_venue_service_id_protocol(
            conn, test_case
        )
        store.input(venue_service_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, VenueServiceProtocol)
            assert result.venue_service
            assert not result.venue_service.is_mandatory

            # check the venue service price has service fee included
            venue_service_details = await conn.fetchrow(
                """
                select  vs.price
                ,       o.service_fee
                from    venue_service vs
                left join venue v on vs.venue_id = v.venue_id
                left join organisation o on v.organisation_id = o.organisation_id
                where   vs.venue_service_id = $1;
                """,
                venue_service_id_protocol.venue_service_id,
            )
            assert venue_service_details

            venue_service_price = venue_service_details.get('price')
            service_fee = venue_service_details.get('service_fee')

            assert (
                result.venue_service.price
                == venue_service_price * (100 + service_fee) / 100
            )


@pytest.mark.asyncio
class TestAllVenueServices:
    @staticmethod
    async def _get_extracted_venue_id_protocol(conn, test_case):
        if test_case == 'venue_with_services':
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    venue_service vs on v.venue_id = vs.venue_id
                join    system_service ss on vs.system_service_id = ss.system_service_id
                where   ss.is_venue = true
                and     vs.is_inventory_enabled is not null
                and     vs.is_enabled is not null
                and     vs.is_on_demand is not null
                order by random()
                limit   1;
                """
            )
        elif test_case == 'venue_without_services':
            venue_id = await conn.fetchval(
                """
                with _selected_random_venue_id as (
                    select venue_id from venue order by random() limit 1
                ),
                _deleted_venue_services as (
                    delete from     venue_service
                    where           venue_id = (select venue_id from _selected_random_venue_id)
                )
                select venue_id from _selected_random_venue_id;
                """
            )
        else:
            venue_id = 999999
        assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'venue_with_services',
                not_raises(Exception),
            ),
            (
                'venue_without_services',
                not_raises(Exception),
            ),
            (
                'invalid_venue_id',
                pytest.raises(NotFoundError),
            ),
        ],
    )
    async def test_all_venue_services(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = AllVenueServices()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_id_protocol = (
            await self._get_extracted_venue_id_protocol(conn, test_case)
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, VenueServicesProtocol)
            assert bool(result.venue_services) == (
                test_case == 'venue_with_services'
            )

            if test_case == 'venue_with_services':
                for service in result.venue_services:
                    assert not service.is_mandatory


@pytest.mark.asyncio
class TestBulkCreatedVenueServices:
    @staticmethod
    async def _get_valid_venue_service(conn):
        service = await conn.fetchrow(
            """
            select      vs.*
            ,           ss.system_service_name
            ,           ss.system_service_type
            ,           ss.expect_quantity
            ,           ss.allow_on_demand
            ,           ss.is_always_on_demand
            ,           ss.is_inventory_allowed
            ,           ss.is_vendor_manageable
            ,           ss.is_venue
            ,           ss.is_space
            ,           ss.order_type
            from        venue_service vs
            join        system_service ss on vs.system_service_id = ss.system_service_id
            where       ss.is_venue is true
            and         vs.is_inventory_enabled is not null
            and         vs.is_enabled is not null
            and         vs.is_on_demand is not null
            and         vs.max_inventory is not null
            order by    random()
            limit       1;
            """
        )
        assert service
        return VenueServiceModel(**service)

    @staticmethod
    async def _get_system_service_id(conn, venue_id):
        system_service_id = await conn.fetchval(
            """
            select  vs.system_service_id
            from    venue_service vs
            where   vs.venue_id != $1
            limit   1;
            """,
            venue_id,
        )
        assert system_service_id
        return system_service_id

    @staticmethod
    def _get_extracted_venue_services_protocol(system_service_id, test_case):
        if test_case == 'empty_services_list':
            return ExtractedVenueServicesToCreateProtocol(
                venue_service_fields=[]
            )

        service = {
            'price': 15.0,
            'vat_rate': 21,
            'description': None,
            'is_inventory_enabled': True,
            'is_enabled': True,
            'is_on_demand': True,
            'max_inventory': 0,
            'venue_service_order_type': OrderItemTypes.PER_HOUR.value,
            'system_service_id': system_service_id,
        }

        if test_case == 'valid_venue_id_valid_service_id_without_price':
            service['price'] = None
            service['vat_rate'] = None
        elif (
            test_case == 'valid_venue_id_valid_service_id_with_price_per_item'
        ):
            service['venue_service_order_type'] = OrderItemTypes.PER_ITEM.value
            service['max_inventory'] = 1
        elif test_case == 'valid_venue_id_valid_service_id_with_price_static':
            service['venue_service_order_type'] = OrderItemTypes.STATIC.value
            service['max_inventory'] = 1

        return ExtractedVenueServicesToCreateProtocol(
            venue_service_fields=[VenueServiceInputModel(**service)]
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'valid_venue_id_valid_service_id_with_price',
                not_raises(Exception),
            ),
            (
                'valid_venue_id_valid_service_id_without_price',
                not_raises(Exception),
            ),
            (
                'valid_venue_id_valid_service_id_with_price_per_item',
                not_raises(Exception),
            ),
            (
                'valid_venue_id_valid_service_id_with_price_static',
                not_raises(Exception),
            ),
            (
                'invalid_service_id',
                pytest.raises(NotFoundError),
            ),
            (
                'invalid_venue_id',
                pytest.raises(NotFoundError),
            ),
            (
                'empty_services_list',
                not_raises(Exception),
            ),
        ],
    )
    async def test_bulk_created_services(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = BulkCreatedVenueServices()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        venue_service = await self._get_valid_venue_service(conn)
        venue_id = (
            999999
            if test_case == 'invalid_venue_id'
            else venue_service.venue_id
        )
        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        system_service_id = (
            999999
            if test_case == 'invalid_service_id'
            else await self._get_system_service_id(conn, venue_id)
        )
        extracted_venue_services_protocol = (
            self._get_extracted_venue_services_protocol(
                system_service_id, test_case
            )
        )
        store.input(extracted_venue_services_protocol)
        assert store.is_active()

        test_case_expected_type_map = {
            'valid_venue_id_valid_service_id_with_price': OrderItemTypes.PER_HOUR,
            'valid_venue_id_valid_service_id_without_price': OrderItemTypes.PER_HOUR,
            'valid_venue_id_valid_service_id_with_price_per_item': OrderItemTypes.PER_ITEM,
            'valid_venue_id_valid_service_id_with_price_static': OrderItemTypes.STATIC,
        }

        test_case_max_inventory_map = {
            'valid_venue_id_valid_service_id_with_price_per_item': 1,
            'valid_venue_id_valid_service_id_with_price_static': 1,
        }

        test_case_service_price_map = {
            'valid_venue_id_valid_service_id_without_price': 0.0,
        }

        test_case_service_vat_rate_map = {
            'valid_venue_id_valid_service_id_without_price': 0,
        }

        with expected_error:
            result = await store.output()

            assert isinstance(result, VenueServicesProtocol)
            assert bool(result.venue_services) == (
                test_case
                in (
                    'valid_venue_id_valid_service_id_with_price',
                    'valid_venue_id_valid_service_id_without_price',
                    'valid_venue_id_valid_service_id_with_price_per_item',
                    'valid_venue_id_valid_service_id_with_price_static',
                )
            )

            for service in result.venue_services:
                assert (
                    service.venue_service_order_type
                    == test_case_expected_type_map.get(test_case)
                )
                assert service.is_enabled
                assert not service.is_mandatory
                assert (
                    service.max_inventory
                    == test_case_max_inventory_map.get(test_case, 0)
                )
                assert service.price == test_case_service_price_map.get(
                    test_case, 15.0
                )
                assert service.vat_rate == test_case_service_vat_rate_map.get(
                    test_case, 21
                )


@pytest.mark.asyncio
class TestBulkUpdatedVenueServices:
    @staticmethod
    async def _get_extracted_venue_services_protocol(conn, test_case):
        if test_case == 'invalid_services':
            fields = [
                VenueServiceUpdateInputModel(
                    venue_service_id=1,
                    is_inventory_enabled=True,
                    is_enabled=True,
                    is_on_demand=True,
                ),
                VenueServiceUpdateInputModel(
                    venue_service_id=999999,
                    is_inventory_enabled=True,
                    is_enabled=True,
                    is_on_demand=True,
                ),
            ]
            return ExtractedVenueServicesToUpdateProtocol(
                venue_service_fields=fields
            )

        service_ids = await conn.fetch(
            """
            select venue_service_id from venue_service limit 3;
            """
        )
        assert service_ids
        fields = [
            VenueServiceUpdateInputModel(
                venue_service_id=service.get('venue_service_id'),
                is_inventory_enabled=True,
                is_enabled=True,
                is_on_demand=True,
            )
            for service in service_ids
        ]
        return ExtractedVenueServicesToUpdateProtocol(
            venue_service_fields=fields
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_services', not_raises(Exception)),
            ('invalid_services', pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_updated_venue_services(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = BulkUpdatedVenueServices()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_services_protocol = (
            await self._get_extracted_venue_services_protocol(conn, test_case)
        )
        store.input(extracted_venue_services_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, VenueServicesProtocol)
            assert result.venue_services

            for service in result.venue_services:
                assert not service.is_mandatory


@pytest.mark.asyncio
class TestBulkDeletedVenueServices:
    @staticmethod
    async def _get_extracted_venue_services_to_delete_protocol(
        conn, test_case
    ):
        if test_case == 'invalid_service_id':
            return ExtractedVenueServicesToDeleteIdsProtocol(
                venue_services_to_delete_ids=[1, 999999]
            )
        elif test_case == 'empty_list':
            return ExtractedVenueServicesToDeleteIdsProtocol(
                venue_services_to_delete_ids=[]
            )

        service_ids = await conn.fetch(
            """
            select venue_service_id from venue_service limit 2;
            """
        )
        assert service_ids
        services = [service.get('venue_service_id') for service in service_ids]
        return ExtractedVenueServicesToDeleteIdsProtocol(
            venue_services_to_delete_ids=services
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_venue_id_protocol_not_empty',
            'invalid_service_id',
            'empty_list',
        ],
    )
    async def test_bulk_deleted_services(
        self,
        db_protocol_rollback,  # conftest fixtures
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = BulkDeletedVenueServices()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_services_to_delete_ids_protocol = (
            await self._get_extracted_venue_services_to_delete_protocol(
                conn, test_case
            )
        )
        store.input(extracted_venue_services_to_delete_ids_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, BulkDeletedVenueServicesProtocol)
        assert result.are_deleted == (test_case != 'empty_list')


@pytest.mark.asyncio
class TestEnsuredVenueServiceId:
    @staticmethod
    async def _existing_venue_service(conn):
        venue_service = await conn.fetchrow(
            """
            select  vs.venue_service_id
            ,       vs.venue_id
            ,       vs.system_service_id
            from    venue_service as vs
            join    venue as v on v.venue_id = vs.venue_id
            order by random()
            limit   1;
            """
        )
        assert venue_service
        return venue_service

    @staticmethod
    async def _not_existing_venue_service(conn):
        venue_and_system_service = await conn.fetchrow(
            """
            select  v.venue_id
            ,       vs.system_service_id
            from    venue as v
            join    venue_service vs on vs.venue_id != v.venue_id
            order by random()
            limit   1;
            """
        )
        assert venue_and_system_service
        return venue_and_system_service

    @staticmethod
    async def _not_existing_venue_and_system_service(conn):
        venue_and_system_service = await conn.fetchrow(
            """
            select  (max(v.venue_id) + 1) as venue_id
            ,       (max(vs.system_service_id) + 1) as system_service_id
            from    venue v
            ,       venue_service vs;
            """
        )
        assert venue_and_system_service
        return venue_and_system_service

    @staticmethod
    def _extracted_venue_id_protocol(venue_id):
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @staticmethod
    def _extracted_system_service_id_protocol(system_service_id):
        return ExtractedSystemServiceIdProtocol(
            system_service_id=system_service_id
        )

    @pytest.mark.parametrize(
        'venue_service_getter,expected_error',
        [
            (
                '_existing_venue_service',
                not_raises(NotFoundError),
            ),
            (
                '_not_existing_venue_service',
                not_raises(NotFoundError),
            ),
            (
                '_not_existing_venue_and_system_service',
                pytest.raises(NotFoundError),
            ),
        ],
    )
    async def test_ensured_venue_service_id(
        self,
        db_connected_protocol,  # conftest fixture
        venue_service_getter,
        expected_error,
    ):
        conn = db_connected_protocol.connection

        ids = await getattr(self, venue_service_getter)(conn)

        ensured_venue_service_id = EnsuredVenueServiceId()

        ensured_venue_service_id.input(db_connected_protocol)
        assert not ensured_venue_service_id.is_active()

        extracted_venue_id_protocol = self._extracted_venue_id_protocol(
            venue_id=ids.get('venue_id')
        )
        ensured_venue_service_id.input(extracted_venue_id_protocol)
        assert not ensured_venue_service_id.is_active()

        extracted_system_service_id_protocol = (
            self._extracted_system_service_id_protocol(
                system_service_id=ids.get('system_service_id')
            )
        )
        ensured_venue_service_id.input(extracted_system_service_id_protocol)
        assert ensured_venue_service_id.is_active()

        with expected_error:
            result = await ensured_venue_service_id.output()

            assert isinstance(result, EnsuredVenueServiceIdProtocol)
            assert hasattr(result, 'venue_service_id')

            venue_service_id = ids.get('venue_service_id')
            if venue_service_id:
                assert result.venue_service_id == venue_service_id
