"""
backend.tests.collection_social_media.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.collection_social_media.models import (
    CollectionSocialMediaModel,
)
from backend.apps.collection_social_media.signals.listed import Listed
from backend.apps.collection_social_media.stores.protocols import (
    AllCollectionSocialMediaProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    _social_media = CollectionSocialMediaModel.model_validate(
        {
            'social_media_id': 1,
            'social_media_link': 'https://facebook.com',
            'label_id': 1,
            'social_media_name': 'facebook',
        }
    )

    def _get_all_collection_social_media_protocol(self):
        return AllCollectionSocialMediaProtocol(
            social_media=[self._social_media]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                Listed,
                '_get_all_collection_social_media_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
