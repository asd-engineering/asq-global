"""
backend.tests.venue.test_signals
"""

import pytest

from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import (
    OutroProtocol,
    GraphOutroProtocol,
)
from backend.apps.venue.models import VenueModel
from backend.apps.venue.signals.created import Created
from backend.apps.venue.signals.deleted import Deleted
from backend.apps.venue.signals.listed import Listed_, Listed
from backend.apps.venue.signals.read import Read
from backend.apps.venue.signals.read_ import Read_
from backend.apps.venue.signals.updated import Updated
from backend.apps.venue.stores.protocols import (
    VenuesProtocol,
)
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.apps.venue.types import VenueType
from backend.utils.requests_mocks import MOCKED_ZAPIER_RESPONSE


@pytest.mark.asyncio
class TestSignals:
    _record = {
        'venue_id': 1,
        'venue_name': 'Radisson Blu Palace Hotel',
        'venue_description': 'Vergaderzalen in Noordwijk',
        'geo_id': 284,
        'working_time': [{'week_day': 1, 'open_time': 540, 'close_time': 600}],
        'address': None,
        'organisation_id': 17,
        'allow_customer_catering': False,
        'contact_name': 'Contact name',
        'contact_phone': '+31638060874',
        'contact_email': 'xxx@asq.global',
        'status': 'REJECTED',
        'is_active': True,
        'venue_slug': 'het-loopbaanhuis-venlo',
        'venue_url': '/u7hKAhuL/het-loopbaanhuis-venlo',
        'venue_images': [],
        'venue_type': VenueType.SOCIAL.value,
    }

    def _get_venues_protocol(self):
        return VenuesProtocol(venues=[VenueModel(**self._record)])

    def _get_venue_protocol(self):
        return VenueProtocol(venue=VenueModel(**self._record))

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Created, '_get_venue_protocol', OutroProtocol),
            (Read_, '_get_venue_protocol', OutroProtocol),
            (Read, '_get_venue_protocol', GraphOutroProtocol),
            (Updated, '_get_venue_protocol', OutroProtocol),
            (Deleted, '_get_venue_protocol', OutroProtocol),
            (Listed_, '_get_venues_protocol', OutroProtocol),
            (Listed, '_get_venues_protocol', GraphOutroProtocol),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        if signal_class in (Created, Deleted):
            signal_.input(
                AnalyticsWebhookProtocol(analytics_data=MOCKED_ZAPIER_RESPONSE)
            )
            assert not signal_.is_active()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert result.is_ready
