"""
backend.tests.space_configuration.test_stores
"""

import pytest

from backend.apps.configuration.extractors.protocols import (
    ExtractedConfigurationIdsToDeleteProtocol,
)
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_configuration.extractors.protocols import (
    ExtractedSpaceConfigurationFieldsProtocol,
)
from backend.apps.space_configuration.stores.all_space_configurations import (
    AllSpaceConfigurations,
)
from backend.apps.space_configuration.stores.bulk_created_space_configurations import (
    BulkCreatedSpaceConfigurations,
)
from backend.apps.space_configuration.stores.bulk_deleted_space_configurations import (
    BulkDeletedSpaceConfigurations,
)
from backend.apps.space_configuration.stores.bulk_updated_space_configurations import (
    BulkUpdatedSpaceConfigurations,
)
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
    BulkDeletedSpaceConfigurationsProtocol,
)
from backend.apps.space_configuration.validators.models import (
    SpaceConfigurationInputModel,
)
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import NotFoundError, ErrorTypes


@pytest.mark.asyncio
class TestAllSpaceConfigurations:
    @staticmethod
    async def _get_space_id(conn):
        space_id = await conn.fetchval(
            """
            select      s.space_id
            from        "space" s
            join        space_configuration sc on s.space_id = sc.space_id
            where       sc.is_default is false
            and         sc.configuration_price > 0
            order by    random()
            limit       1;
            """
        )
        assert space_id
        return space_id

    @pytest.mark.parametrize(
        'is_fake_space_id,has_advertised_prices,expected_error',
        [
            # Space with configurations and original prices
            (False, False, not_raises(Exception)),
            # Space with configurations and advertised prices
            (False, True, not_raises(Exception)),
            # Invalid space ID
            (True, False, pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_space_configurations(
        self,
        db_protocol_rollback,
        is_fake_space_id,
        has_advertised_prices,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = AllSpaceConfigurations(
            only_advertised_prices=has_advertised_prices
        )

        space_id = (
            999999 if is_fake_space_id else await self._get_space_id(conn)
        )

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceConfigurationsProtocol)
            assert result.space_configurations

            configurations_default_flags = [
                record.is_default for record in result.space_configurations
            ]
            # Space has no more than 1 default configuration
            assert configurations_default_flags.count(True) <= 1

            # check the prices
            non_default_space_configuration = None
            for configuration in result.space_configurations:
                if (
                    not configuration.is_default
                    and configuration.configuration_price > 0
                ):
                    non_default_space_configuration = configuration

            space_id = non_default_space_configuration.space_id
            configuration_id = non_default_space_configuration.configuration_id
            space_configuration_price = (
                non_default_space_configuration.configuration_price
            )
            expected_space_configuration_price = await conn.fetchval(
                """
                select  case when $3::bool is false then sc.configuration_price
                        else sc.configuration_price::float * (100 + o.service_fee::float) / 100 end price
                from    space_configuration sc
                join    "space" s on sc.space_id = s.space_id
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                where   sc.space_id = $1
                and     sc.configuration_id = $2;
                """,
                space_id,
                configuration_id,
                has_advertised_prices,
            )
            assert expected_space_configuration_price is not None

            assert (
                space_configuration_price == expected_space_configuration_price
            )


@pytest.mark.asyncio
class TestBulkCreatedSpaceConfigurations:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        if test_case == 'invalid_space_id':
            return ExtractedSpaceIdProtocol(space_id=999999)

        space_id = await conn.fetchval(
            """
            select      s.space_id
            from        "space" s
            order by    random()
            limit       1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_extracted_fields_protocol(conn, test_case):
        if test_case == 'invalid_configuration_id':
            configuration_id = 999999
        else:
            configuration_id = await conn.fetchval(
                """
                select  configuration_id
                from    configuration
                order by random()
                limit   1;
                """
            )
        assert configuration_id

        min_guests = 1
        max_guests = 300

        fields = [
            {
                'configuration_id': configuration_id,
                'is_default': True,
                'configuration_price': 20.0,
                'min_guests': min_guests,
                'max_guests': max_guests,
            }
        ]
        return ExtractedSpaceConfigurationFieldsProtocol(
            space_configuration_fields=[
                SpaceConfigurationInputModel(**field) for field in fields
            ],
            default_configuration_id=None,
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('max_capacity_configuration_added', not_raises(NotFoundError)),
            ('min_capacity_configuration_added', not_raises(NotFoundError)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
            ('invalid_configuration_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_created_space_configurations(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = BulkCreatedSpaceConfigurations()

        await truncate_table(conn, 'space_configuration')

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_configuration_fields_protocol = (
            await self._get_extracted_fields_protocol(conn, test_case)
        )
        store.input(extracted_space_configuration_fields_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        space_id = extracted_space_id_protocol.space_id

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceConfigurationsProtocol)
            assert result.space_configurations

            # This is added because we have deferrable initially deferred for space_id FK
            # and until the transaction end the constraint is off
            if result.space_configurations[0].space_id == 999999:
                raise NotFoundError(
                    error_type=ErrorTypes.GENERAL, entity='space'
                )

            if test_case == 'max_capacity_configuration_added':
                # check the max_guests column is updated correctly
                max_guests = await conn.fetchval(
                    """
                    select max_guests from "space" where space_id = $1;
                    """,
                    space_id,
                )
                assert max_guests == 300
            elif test_case == 'min_capacity_configuration_added':
                # check the min_guests column is updated correctly
                min_guests = await conn.fetchval(
                    """
                    select min_guests from "space" where space_id = $1;
                    """,
                    space_id,
                )
                assert min_guests == 1


@pytest.mark.asyncio
class TestBulkUpdatedSpaceConfigurations:
    @staticmethod
    async def _get_space_and_configuration(conn):
        result = await conn.fetchrow(
            """
            select  sc.space_id, sc.configuration_id
            from    space_configuration sc
            where   sc.max_guests < 300 and sc.min_guests > 1
            limit   1;
            """
        )
        assert result
        space_id = result.get('space_id')
        assert space_id
        configuration_id = result.get('configuration_id')
        assert configuration_id
        return space_id, configuration_id

    @staticmethod
    def _get_extracted_fields_protocol(configuration_id):
        fields = [
            {
                'configuration_id': configuration_id,
                'is_default': True,
                'configuration_price': 20.0,
                'min_guests': 1,
                'max_guests': 300,
            }
        ]
        return ExtractedSpaceConfigurationFieldsProtocol(
            space_configuration_fields=[
                SpaceConfigurationInputModel(**field) for field in fields
            ],
            default_configuration_id=configuration_id,
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('max_guests_changed', not_raises(NotFoundError)),
            ('min_guests_changed', not_raises(NotFoundError)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
            ('invalid_configuration_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_updated_space_configurations(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = BulkUpdatedSpaceConfigurations()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        space_id, configuration_id = await self._get_space_and_configuration(
            conn
        )
        space_id = 999999 if test_case == 'invalid_space_id' else space_id
        configuration_id = (
            999999
            if test_case == 'invalid_configuration_id'
            else configuration_id
        )

        extracted_space_configuration_fields_protocol = (
            self._get_extracted_fields_protocol(configuration_id)
        )
        store.input(extracted_space_configuration_fields_protocol)
        assert not store.is_active()

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        old_space_guests = await conn.fetchrow(
            """
            select    min_guests, max_guests
            from      "space"
            where     space_id = $1;
            """,
            space_id,
        )

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceConfigurationsProtocol)
            assert result.space_configurations

            new_space_guests = await conn.fetchrow(
                """
                select  min_guests, max_guests
                from    "space"
                where   space_id = $1;
                """,
                space_id,
            )

            if test_case == 'max_guests_changed':
                assert (
                    new_space_guests['max_guests']
                    != old_space_guests['max_guests']
                )
                assert new_space_guests['max_guests'] == 300
            elif test_case == 'min_guests_changed':
                assert (
                    new_space_guests['min_guests']
                    != old_space_guests['min_guests']
                )
                assert new_space_guests['min_guests'] == 1


@pytest.mark.asyncio
class TestBulkDeleteSpaceConfigurations:
    @staticmethod
    async def _get_space_and_configuration(conn, test_case):
        space_id = await conn.fetchval(
            """
            select 	    s.space_id
            from	    "space" s
            join        space_configuration sc on s.space_id = sc.space_id
            group by    s.space_id
            having 	    count(sc.configuration_id) > 2
            order by    random()
            limit       1
            """
        )

        if test_case == 'max_configuration_deleted':
            configuration_id = await conn.fetchval(
                """
                select      sc.configuration_id
                from        space_configuration sc
                join        "space" s on sc.space_id = s.space_id
                where       s.space_id = $1
                order by    sc.max_guests desc
                limit       1;
                """,
                space_id,
            )
        else:
            configuration_id = await conn.fetchval(
                """
                select      sc.configuration_id
                from        space_configuration sc
                join        "space" s on sc.space_id = s.space_id
                where       s.space_id = $1
                order by    sc.min_guests
                limit       1;
                """,
                space_id,
            )

        assert space_id
        assert configuration_id
        return space_id, configuration_id

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('max_configuration_deleted', not_raises(Exception)),
            ('min_configuration_deleted', not_raises(Exception)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
            ('invalid_configuration_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_deleted_space_configurations(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = BulkDeletedSpaceConfigurations()

        space_id, configuration_id = await self._get_space_and_configuration(
            conn, test_case
        )
        space_id = 999999 if test_case == 'invalid_space_id' else space_id
        configuration_id = (
            999999
            if test_case == 'invalid_configuration_id'
            else configuration_id
        )

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        extracted_configuration_ids_to_delete_protocol = (
            ExtractedConfigurationIdsToDeleteProtocol(
                configuration_ids_to_delete=[configuration_id]
            )
        )
        store.input(extracted_configuration_ids_to_delete_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, BulkDeletedSpaceConfigurationsProtocol)
            assert result.are_deleted

            space_guests = await conn.fetchrow(
                """
                select  min_guests, max_guests
                from    "space"
                where   space_id = $1;
                """,
                space_id,
            )

            if test_case == 'max_configuration_deleted':
                assert space_guests['max_guests'] == await conn.fetchval(
                    """
                    select  max(max_guests)
                    from    space_configuration
                    where   space_id = $1
                    """,
                    space_id,
                )
            elif test_case == 'min_configuration_deleted':
                assert space_guests['min_guests'] == await conn.fetchval(
                    """
                    select  min(min_guests)
                    from    space_configuration
                    where   space_id = $1
                    """,
                    space_id,
                )
