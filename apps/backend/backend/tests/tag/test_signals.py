"""
backend.tests.tag.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.tag.models import TagModel
from backend.apps.tag.signals.listed import Listed
from backend.apps.tag.stores.protocols import TagsProtocol


TAG = {
    'tag_id': 1,
    'importance': 1,
    'nl': 'test',
    'en': 'test',
}


@pytest.mark.asyncio
class TestSignals:
    @staticmethod
    def _get_all_tags_protocol():
        return TagsProtocol(tags=[TagModel(**TAG)])

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                Listed,
                '_get_all_tags_protocol',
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
        assert result.is_ready
