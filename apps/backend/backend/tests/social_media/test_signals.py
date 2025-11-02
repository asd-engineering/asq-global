"""
backend.tests.social_media.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.social_media.models import SocialMediaModel
from backend.apps.social_media.signals.listed import Listed
from backend.apps.social_media.stores.protocols import AllSocialMediaProtocol


@pytest.mark.asyncio
class TestSignals:
    social_media = SocialMediaModel(
        social_media_id=1,
        social_media_name='facebook',
        label_id=1,
    )

    def _get_all_social_media_protocol(self):
        return AllSocialMediaProtocol(social_media=[self.social_media])

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                Listed,
                '_get_all_social_media_protocol',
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
