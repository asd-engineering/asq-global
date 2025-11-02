"""
backend.tests.venue_feature.test_stores
"""

import pytest

from backend.apps.feature.validators.protocols import ValidFeatureIdsProtocol
from backend.apps.feature.validators.protocols import (
    ValidFeatureIdsToDeleteProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_feature.stores.all_venue_features import (
    AllVenueFeatures,
)
from backend.apps.venue_feature.stores.protocols import VenueFeaturesProtocol
from backend.apps.venue_feature.stores.bulk_created_venue_features import (
    BulkCreatedVenueFeatures,
)
from backend.apps.venue_feature.stores.bulk_deleted_venue_features import (
    BulkDeletedVenueFeatures,
)
from backend.apps.venue_feature.stores.protocols import (
    BulkDeletedVenueFeaturesProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


@pytest.mark.asyncio
class TestAllVenueFeatures:
    @staticmethod
    async def _get_extracted_venue_id_protocol(
        conn, has_features=True, is_fake_venue_id=False
    ):
        if is_fake_venue_id:
            return ExtractedVenueIdProtocol(venue_id=999999)

        if has_features:
            venue_id = await conn.fetchval(
                """
                select venue_id from venue_feature order by random() limit 1;
                """
            )
        else:
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                left join venue_feature vf on v.venue_id = vf.venue_id
                where   vf.venue_id is null
                order by random()
                limit   1;
                """
            )
        assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @pytest.mark.parametrize(
        'has_features,is_fake_venue_id,expected_error',
        [
            # Venue with features
            (True, False, not_raises(NotFoundError)),
            # Venue without features
            (False, False, not_raises(NotFoundError)),
            # Invalid venue ID
            (True, True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_venue_features(
        self,
        db_protocol_rollback,
        has_features,
        is_fake_venue_id,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = AllVenueFeatures()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_id_protocol = (
            await self._get_extracted_venue_id_protocol(
                conn, has_features, is_fake_venue_id
            )
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, VenueFeaturesProtocol)
            assert bool(result.venue_features) == has_features


@pytest.mark.asyncio
class TestBulkCreatedVenueFeatures:
    @staticmethod
    async def _get_venue_id_and_feature_id(
        db_protocol_rollback, has_features=False, is_fake_feature_type=False
    ):
        conn = db_protocol_rollback.connection
        if has_features:
            venue = await conn.fetchrow(
                """
                select  vf.venue_id, vf.feature_id
                from    venue_feature vf
                join    feature f on vf.feature_id = f.feature_id
                where   f.feature_type = 'VENUE'
                order by random()
                limit   1;
                """
            )
        else:
            feature_type = 'SPACE' if is_fake_feature_type else 'VENUE'

            venue = await conn.fetchrow(
                """
                select  vf.venue_id, f.feature_id
                from    venue_feature vf
                join lateral (
                        select	f2.feature_id
                        from    feature f2
                        where   f2.feature_id != vf.feature_id
                        and     f2.feature_type = $1::featuretypes
                        limit   1
                ) f on true
                group by vf.venue_id, f.feature_id
                having  count(vf.feature_id) < 3
                order by random()
                limit   1;
                """,
                feature_type,
            )
        assert venue
        venue = dict(venue)
        venue_id, feature_id = [v[1] for v in venue.items()]
        assert venue_id
        assert feature_id
        return venue_id, feature_id

    @pytest.mark.parametrize(
        'has_features,is_fake_venue_id,is_fake_feature_id,is_fake_feature_type,expected_error',
        [
            # Valid venue ID, adding new features
            (False, False, False, False, not_raises(NotFoundError)),
            # Valid venue ID, adding already existing features
            (True, False, False, False, not_raises(NotFoundError)),
            # Invalid venue ID
            (False, True, False, False, pytest.raises(NotFoundError)),
            # Invalid feature ID
            (False, False, True, False, pytest.raises(NotFoundError)),
            # Invalid feature type
            (False, False, False, True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_created_venue_features(
        self,
        db_protocol_rollback,
        has_features,
        is_fake_venue_id,
        is_fake_feature_id,
        is_fake_feature_type,
        expected_error,
    ):
        store = BulkCreatedVenueFeatures()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        venue_id, feature_id = await self._get_venue_id_and_feature_id(
            db_protocol_rollback, has_features, is_fake_feature_type
        )

        venue_id = 999999 if is_fake_venue_id else venue_id
        feature_id = 999999 if is_fake_feature_id else feature_id

        valid_features_ids_protocol = ValidFeatureIdsProtocol(
            feature_ids=[feature_id]
        )
        store.input(valid_features_ids_protocol)
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, VenueFeaturesProtocol)
            assert result.venue_features


@pytest.mark.asyncio
class TestBulkDeletedVenueFeatures:
    @staticmethod
    async def _get_venue_id_and_feature_id(
        db_protocol_rollback, has_features=False
    ):
        conn = db_protocol_rollback.connection
        if has_features:
            venue = await conn.fetchrow(
                """
                -- random venue ID with at most 3 features and feature ID which is already assigned
                select  vf.venue_id, vf.feature_id
                from    venue_feature vf
                join    feature f on vf.feature_id = f.feature_id
                where   f.feature_type = 'VENUE'
                order by random()
                limit   1;
                """
            )
        else:
            venue = await conn.fetchrow(
                """
                -- random venue ID and feature ID which isn't assigned yet
                select		v.venue_id, f.feature_id
                from		venue v
                left join	venue_feature vf on vf.venue_id = v.venue_id
                join		feature f on true
                where		vf.venue_id is null
                and         f.feature_type = 'VENUE'
                order by 	random()
                limit       1;
                """
            )
        assert venue
        venue = dict(venue)
        venue_id, feature_id = [v[1] for v in venue.items()]
        assert venue_id
        assert feature_id
        return venue_id, feature_id

    @pytest.mark.parametrize(
        'is_fake_venue_id,is_fake_feature_id,has_features,expected_error',
        [
            # Valid venue ID, delete the existing venue feature
            (False, False, True, not_raises(NotFoundError)),
            # Valid venue ID, delete not linked feature
            (False, False, False, pytest.raises(NotFoundError)),
            # Invalid venue ID
            (True, False, False, pytest.raises(NotFoundError)),
            # Invalid feature ID
            (False, True, False, pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_deleted_venue_features(
        self,
        db_protocol_rollback,
        is_fake_venue_id,
        is_fake_feature_id,
        has_features,
        expected_error,
    ):
        store = BulkDeletedVenueFeatures()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        venue_id, feature_id = await self._get_venue_id_and_feature_id(
            db_protocol_rollback, has_features
        )
        venue_id = 999999 if is_fake_venue_id else venue_id
        feature_id = 999999 if is_fake_feature_id else feature_id

        valid_feature_ids_to_delete_protocol = ValidFeatureIdsToDeleteProtocol(
            feature_ids_to_delete=[feature_id]
        )
        store.input(valid_feature_ids_to_delete_protocol)
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, BulkDeletedVenueFeaturesProtocol)
            assert result.are_deleted
