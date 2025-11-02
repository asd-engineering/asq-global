"""
backend.tests.image.test_mutations
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestImageMutations(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/image/queries/bulk_create_space_images.gql'

    @pytest.mark.parametrize(
        'is_valid_image_id,expected_error',
        [
            # Valid images_ids
            (True, not_raises(TypeError)),
            # Invalid images_ids
            (False, pytest.raises(TypeError)),
        ],
    )
    async def test_bulk_create_space_images(
        self,
        expected_error,
        is_valid_image_id,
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

            owner_with_space = dict(owner_with_space)
            space_id = owner_with_space.pop('space_id')

            image_id = (
                await conn.fetchval(
                    """
                    select  image_id
                    from    image
                    where   entity_type = 'SPACE'::imageentitytypes
                    limit   1;
                    """
                )
                if is_valid_image_id
                else 999999
            )
            assert image_id

            # delete all the previous space images
            await conn.execute(
                """
                delete from image where entity_type = 'SPACE'::imageentitytypes and entity_id = $1
                """,
                space_id,
            )

            # set up request object with account record
            req = ttftt_engine_context['req']
            req['account'] = AccountModel.model_validate(owner_with_space)
            ttftt_engine_context['req'] = req

        with expected_error:
            variables = {
                'images_ids': [image_id],
                'space_id': space_id,
            }

            result = await ttftt_engine.execute(
                self._read_gql(),
                variables=variables,
                context=ttftt_engine_context,
            )
            space_images = result['data']['bulk_create_space_images']
            assert space_images
            assert space_images[0]['entity_id'] == space_id
