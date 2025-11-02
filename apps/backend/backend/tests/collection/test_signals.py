"""
backend.tests.collection.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.collection.models import CollectionModel
from backend.apps.collection.signals.created import Created
from backend.apps.collection.signals.read import Read
from backend.apps.collection.signals.updated import Updated
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.collection_social_media.stores.protocols import (
    AllCollectionSocialMediaProtocol,
)
from backend.apps.image.stores.protocols import ImagesProtocol


@pytest.mark.asyncio
class TestSignals:
    _record = {
        'collection_id': 1,
        'collection_name': 'Collection name',
        'image_id': 1,
        'slug': 'slfjgskgsljgl',
        'has_public_page': True,
    }

    def _get_collection_protocol(self):
        return CollectionProtocol(
            collection=CollectionModel.model_validate(self._record)
        )

    @pytest.mark.parametrize(
        'signal_class',
        [
            Read,
            Updated,
            Created,
        ],
    )
    async def test_signals(self, signal_class):
        signal_ = signal_class()

        if signal_class == Updated:
            all_collection_social_media_protocol = (
                AllCollectionSocialMediaProtocol(social_media=[])
            )
            signal_.input(all_collection_social_media_protocol)
            assert not signal_.is_active()

        if signal_class == Created:
            all_collection_social_media_protocol = (
                AllCollectionSocialMediaProtocol(social_media=[])
            )
            signal_.input(all_collection_social_media_protocol)
            assert not signal_.is_active()

            images_protocol = ImagesProtocol(images=[])
            signal_.input(images_protocol)
            assert not signal_.is_active()

        collection_protocol = self._get_collection_protocol()
        signal_.input(collection_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, GraphOutroProtocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
