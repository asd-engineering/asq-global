"""
backend.tests.venue_tag.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.venue_tag.models import VenueTagModel
from backend.apps.venue_tag.signals.listed import Listed
from backend.apps.venue_tag.stores.protocols import VenueTagsProtocol


VENUE_TAG = {
    'tag_id': 1,
    'importance': 1,
    'nl': 'test',
    'en': 'test',
    'is_active': True,
}


@pytest.mark.asyncio
class TestSignals:
    @staticmethod
    def _get_venue_tags_protocol():
        return VenueTagsProtocol(venue_tags=[VenueTagModel(**VENUE_TAG)])

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                Listed,
                '_get_venue_tags_protocol',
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
