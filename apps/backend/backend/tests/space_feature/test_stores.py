"""
backend.tests.space_feature.test_stores
"""

import pytest

from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsProtocol,
)
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_feature.stores.bulk_created_space_features import (
    BulkCreatedSpaceFeatures,
)
from backend.apps.space_feature.stores.protocols import SpaceFeaturesProtocol
from backend.apps.space_feature.stores.all_space_features import (
    AllSpaceFeatures,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


@pytest.mark.asyncio
class TestAllSpaceFeatures:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        space_id = 999999

        if test_case == 'valid_space_id_with_features':
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    space_feature sf on s.space_id = sf.space_id
                order by random()
                limit   1;
                """
            )
        elif test_case == 'valid_space_id_without_features':
            space_id = await conn.fetchval(
                """
                with _selected_space_id as (
                    select space_id from "space" order by random() limit 1
                ),
                _deleted_features as (
                    delete from space_feature where space_id = (select space_id from _selected_space_id)
                )
                select space_id from _selected_space_id;
                """
            )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_space_id_with_features', not_raises(Exception)),
            ('valid_space_id_without_features', not_raises(Exception)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_space_features(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = AllSpaceFeatures()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceFeaturesProtocol)
            assert bool(result.space_features) == (
                test_case == 'valid_space_id_with_features'
            )


@pytest.mark.asyncio
class TestBulkCreatedSpaceFeatures:
    @staticmethod
    async def _get_extracted_features_ids_protocol(conn, test_case):
        if test_case == 'invalid_feature_ids':
            feature_ids = [999999]
        elif test_case == 'no_features_added_to_the_valid_space':
            feature_ids = []
        else:
            feature_ids = await conn.fetchval(
                """
                select  array_agg(f.feature_id)
                from    feature f
                where   f.feature_type = 'SPACE'::featuretypes
                order by random()
                limit   2;
                """
            )
        return ExtractedFeatureIdsProtocol(feature_ids=feature_ids)

    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        if test_case == 'invalid_space_id':
            space_id = 888888
        else:
            space_id = await conn.fetchval(
                """
                select space_id from "space" order by random() limit 1;
                """
            )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_features_added_to_the_valid_space', not_raises(Exception)),
            ('no_features_added_to_the_valid_space', not_raises(Exception)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
            ('invalid_feature_ids', pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_created_space_features(
        self,
        db_protocol_rollback,  # conftest_fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = BulkCreatedSpaceFeatures()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        extracted_feature_ids_protocol = (
            await self._get_extracted_features_ids_protocol(conn, test_case)
        )
        store.input(extracted_feature_ids_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceFeaturesProtocol)
            assert bool(result.space_features) == (
                test_case == 'valid_features_added_to_the_valid_space'
            )
            assert sorted(
                [feature.feature_id for feature in result.space_features]
            ) == sorted(extracted_feature_ids_protocol.feature_ids)
            assert sorted(
                [feature.feature_id for feature in result.space_features]
            ) == sorted(
                feature['feature_id']
                for feature in await conn.fetch(
                    """
                    select  sf.feature_id
                    from    space_feature sf
                    where   sf.space_id = $1;
                    """,
                    extracted_space_id_protocol.space_id,
                )
            )
