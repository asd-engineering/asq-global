"""
backend.tests.space_feature.test_mutations
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestBulkCreateSpaceFeaturesMutation(GQLReadingMixin):
    GQL_FILE_PATH = (
        'tests/space_feature/queries/bulk_create_space_features.gql'
    )

    async def test_bulk_create_space_features(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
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

            # delete space features if exist
            await conn.fetchval(
                """
                delete from space_feature
                where space_id = $1;
                """,
                space_id,
            )

            # ensure the space has no features
            initial_space_features_number = await conn.fetchval(
                """
                select count(1) from space_feature where space_id = $1;
                """,
                space_id,
            )
            assert not initial_space_features_number

            feature_ids = await conn.fetch(
                """
                select feature_id from feature where feature_type = 'SPACE'::featuretypes limit 2;
                """
            )
            assert feature_ids
            feature_ids = [feature['feature_id'] for feature in feature_ids]

        # set up request object with account record
        req = ttftt_engine_context['req']
        req['account'] = AccountModel(**owner_with_space)
        ttftt_engine_context['req'] = req

        # add new space features
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'space_id': space_id,
                'feature_ids': feature_ids,
            },
        )

        async with pool.acquire() as conn:
            # check the new number of features changed (DB commit was successful)
            new_space_features_number = await conn.fetchval(
                """
                select count(1) from space_feature where space_id = $1;
                """,
                space_id,
            )

        # check the inserted data is correct
        space_features = result['data']['bulk_create_space_features']
        assert initial_space_features_number != new_space_features_number
        assert isinstance(space_features, list)
        assert space_features[0]['feature_id']
        assert space_features[0]['feature_type']
        assert space_features[0]['feature_name']
