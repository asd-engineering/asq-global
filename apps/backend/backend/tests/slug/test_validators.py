"""
backend.tests.slug.test_validators
"""

import pytest
from pydantic import ValidationError

from backend.apps.slug.extractors.protocols import ExtractedSlugLevelsProtocol
from backend.apps.slug.validators.completed_instance_by_slug import (
    CompletedInstanceBySlug,
)
from backend.apps.slug.validators.protocols import (
    CompletedInstanceBySlugProtocol,
)
from backend.apps.slug.validators.slug_levels import SlugLevels
from backend.apps.slug.validators.protocols import SlugLevelsProtocol
from backend.apps.slug.models import SlugModel
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.venue.models import VenueModel
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.apps.venue.types import VenueType
from backend.tests.conftest import not_raises
from backend.utils.exceptions import RequestDataError


RAW_SLUG = {'slug': 'wnRxb1aw/garden-cafe/#101'}


@pytest.mark.asyncio
class TestSlugModel:
    async def test_model_success(self):
        model = SlugLevelsProtocol(slug=RAW_SLUG)

        assert isinstance(model.slug, SlugModel)
        assert model.slug.venue_hash
        assert model.slug.venue_slug
        assert model.slug.space_reference

    async def test_model_fail(self):
        # venue_hash length too short
        with pytest.raises(ValidationError) as exc_info:
            short_slug = {'slug': '123456/garden-cafe/#101'}
            SlugLevelsProtocol(slug=short_slug)

        for error in exc_info.value.errors():
            assert error['loc'] == ('slug', 'venue_hash')
            assert error['type'] == 'string_too_short'

        # Type must be a dict
        with pytest.raises(ValidationError) as exc_info:
            SlugLevelsProtocol(slug=[])

        for error in exc_info.value.errors():
            assert error['loc'] == ('slug',)
            assert error['type'] == 'dict_type'

        # Slug level error
        with pytest.raises(RequestDataError):
            level_error_slug = {'slug': '/one-level-slug/'}
            SlugLevelsProtocol(slug=level_error_slug)


@pytest.mark.asyncio
class TestSpecificSlugLevels:
    @staticmethod
    def _get_slug_levels_protocol(is_slug_valid):
        slug = RAW_SLUG if is_slug_valid else {'slug': 'slug'}
        return ExtractedSlugLevelsProtocol(slug_fields=slug)

    @pytest.mark.parametrize(
        'is_slug_valid,expected_error',
        [
            (True, not_raises(RequestDataError)),
            (False, pytest.raises(RequestDataError)),
        ],
    )
    async def test_specific_slug_levels(self, is_slug_valid, expected_error):
        slug_levels = SlugLevels()

        slug_levels_protocol = self._get_slug_levels_protocol(is_slug_valid)
        slug_levels.input(slug_levels_protocol)
        assert slug_levels.is_active()

        with expected_error:
            result = await slug_levels.output()
            assert isinstance(result, SlugLevelsProtocol)
            assert isinstance(result.slug, SlugModel)
            assert result.slug.venue_hash
            assert result.slug.space_reference


@pytest.mark.asyncio
class TestCompletedInstanceBySlug:
    @staticmethod
    def _get_specific_space_protocol():
        record = {
            'space_id': 2,
            'venue_id': 3,
            'space_name': 'UHtQngzSaD500zjb',
            'internal_name': 'UHtQngzSaD500zjb',
            'address': 'Address',
            'space_reference': '120',
            'booking_limit': 5,
            'space_size': 30,
            'has_discount': False,
            'wifi_code': '1234',
            'wifi_name': 'zSO9h',
            'space_booking_type': 'MANUAL',
            'cancellation_th': 24,
            'book_before_min_th': 24,
            'book_before_max_th': 24,
            'short_day_price': 15.0,
            'half_day_price': 25.0,
            'day_price': 35.0,
            'full_day_price': 50.0,
            'preparation_time': 24,
            'service_break': 30,
            'status': 'REJECTED',
            'space_url': 'vOGSLN3dQi2Nf6',
            'is_active': False,
            'max_guests': 5,
            'space_categories': [],
            'space_images': [],
            'space_availability': [],
        }
        return SpaceProtocol(space=SpaceModel(**record))

    @staticmethod
    def _get_specific_venue_protocol():
        record = {
            'venue_id': 3,
            'venue_name': 'Maliebaan45',
            'venue_description': 'Maliebaan45 is een prachtig pand met volop ruimte voor werken',
            'geo_id': 51,
            'organisation_id': 82,
            'allow_customer_catering': False,
            'contact_name': 'Contact name',
            'contact_phone': '+31638060874',
            'contact_email': 'xxx@asq.global',
            'venue_hash': 'Rvccxea2',
            'venue_slug': 'maliebaan45',
            'venue_url': '/Rvccxea2/maliebaan45',
            'working_time': [],
            'is_active': True,
            'venue_images': [],
            'venue_type': VenueType.SOCIAL.value,
        }
        return VenueProtocol(venue=VenueModel(**record))

    @pytest.mark.parametrize(
        'protocol,expected_model',
        [
            # Space
            ('_get_specific_space_protocol', SpaceModel),
            # Venue
            ('_get_specific_venue_protocol', VenueModel),
        ],
    )
    async def test_completed_instance_by_slug(self, protocol, expected_model):
        completed = CompletedInstanceBySlug()

        input_protocol = getattr(self, protocol)()
        completed.input(input_protocol)

        result = await completed.output()
        assert isinstance(result, CompletedInstanceBySlugProtocol)
        assert result.record
        assert isinstance(result.record, expected_model)
