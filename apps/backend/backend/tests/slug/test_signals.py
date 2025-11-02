"""
backend.tests.slug.test_signals
"""

import pytest

from backend.apps.base.protocols import OutroProtocol
from backend.apps.slug.signals.read import Read
from backend.apps.slug.validators.protocols import (
    CompletedInstanceBySlugProtocol,
)
from backend.apps.venue.models import VenueModel
from backend.apps.venue.types import VenueType


RECORD = {
    'venue_id': 60,
    'venue_name': 'Test',
    'geo_id': 1,
    'organisation_id': 1,
    'venue_images': [],
    'working_time': [],
    'allow_customer_catering': False,
    'contact_name': 'Test',
    'contact_email': 'test@asq.global',
    'venue_slug': 'wnRxb1aw/garden-cafe/#101',
    'venue_url': '/url',
    'space_id': 1,
    'space_name': 'Space Name',
    'internal_name': 'Space name',
    'space_reference': '101',
    'space_description': 'Custom space description',
    'access_instructions': 'On the corner near shopping mall',
    'booking_limit': 100,
    'space_size': 1,
    'has_discount': True,
    'discount_percentage': 10,
    'discount_description': 'description',
    'wifi_name': 'wifi_name',
    'wifi_code': '123',
    'space_booking_type': 'MANUAL',
    'cancellation_th': 10,
    'book_before_min_th': 30,
    'book_before_max_th': 40,
    'host_approval_th': 10,
    'short_day_price': 50,
    'half_day_price': 100,
    'day_price': 100,
    'full_day_price': 200,
    'service_break': 10,
    'label_id': 1,
    'status': 'APPROVED',
    'space_url': '/sdfsdf/sdfgsd/101',
    'is_active': True,
    'space_availability': [],
    'space_categories': [],
    'space_images': [],
    'venue_type': VenueType.SOCIAL.value,
}


@pytest.mark.asyncio
class TestRead:
    async def test_read(self):
        read = Read()

        completed_instance_by_slug_protocol = CompletedInstanceBySlugProtocol(
            record=VenueModel(**RECORD)
        )
        read.input(completed_instance_by_slug_protocol)
        assert read.is_active()
        result = await read.output()

        assert isinstance(result, OutroProtocol)
        assert result.is_ready
        assert result.response.status == 200
