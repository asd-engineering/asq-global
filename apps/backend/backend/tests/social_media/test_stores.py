"""
backend.tests.social_media.test_stores
"""

import pytest

from backend.apps.social_media.stores.all_social_media import AllSocialMedia
from backend.apps.social_media.stores.protocols import AllSocialMediaProtocol


@pytest.mark.asyncio
class TestAllSocialMedia:
    async def test_all_social_media(
        self,
        db_protocol_rollback,
    ):
        store = AllSocialMedia()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AllSocialMediaProtocol)
        assert result.social_media
