"""
backend.tests.location.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.location.models import (
    LocationModel,
    LocationSeoModel,
    CityFAQModel,
    CitySEOExtraModel,
)
from backend.apps.location.signals.listed import (
    Listed,
    ListedLocationFaqs,
    ListedLocationSeoExtra,
    ListedPopularLocations,
)
from backend.apps.location.signals.read import Read, ReadLocationSeo
from backend.apps.location.stores.protocols import (
    SeoEntitiesProtocol,
    SeoCityVenuesProtocol,
    SeoEntityProtocol,
    LocationSeoProtocol,
    LocationFaqsProtocol,
    LocationSeoExtraProtocol,
    AllPopularLocationsProtocol,
)
from backend.apps.location.types import LocationType
from backend.apps.venue.models import VenueModel
from backend.apps.venue.types import VenueType


@pytest.mark.asyncio
class TestSignals:
    _seo_record = {
        'seo_entity_id': 1,
        'seo_entity_name': 'Amsterdam',
        'seo_entity_name_en': 'Amsterdam',
        'seo_entity_type': LocationType.CITY.value,
        'seo_entity_slug': '/noord-holland/amsterdam',
        'counter': 15,
        'label_id': 1,
        'latitude': 52.29719,
        'longitude': 4.888801,
    }

    _location_seo = {
        'location_id': 1,
        'h1': 'Text',
        'language': 'NL',
        'meta_title': 'Text',
        'meta_description': 'Text',
        'h2': 'Text',
    }

    _location_faqs = [
        {
            'city_id': 1,
            'language': 'NL',
            'question': 'Text',
            'answer': 'Text',
        }
    ]

    _location_seo_extras = [
        {
            'city_id': 1,
            'language': 'NL',
            'title': 'Text',
            'description': 'Text',
        }
    ]

    _venue_record = {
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
        'min_price': 100.0,
        'venue_type': VenueType.SOCIAL.value,
    }

    def _get_seo_entities_protocol(self):
        return SeoEntitiesProtocol(
            result=[LocationModel(**self._seo_record)],
            page=1,
            size=12,
            total_pages=12,
        )

    def _get_seo_city_venues_protocol(self):
        return SeoCityVenuesProtocol(
            result=[VenueModel(**self._venue_record)],
            page=1,
            size=12,
            total_pages=12,
        )

    def _get_seo_entity_protocol(self):
        return SeoEntityProtocol(seo_entity=LocationModel(**self._seo_record))

    def _get_location_seo_protocol(self):
        return LocationSeoProtocol(seo=LocationSeoModel(**self._location_seo))

    def _get_location_faqs_protocol(self):
        return LocationFaqsProtocol(
            faqs=[CityFAQModel(**faq) for faq in self._location_faqs]
        )

    def _get_location_seo_extra_protocol(self):
        return LocationSeoExtraProtocol(
            seo_extra=[
                CitySEOExtraModel(**seo_extra)
                for seo_extra in self._location_seo_extras
            ]
        )

    @staticmethod
    def _get_popular_locations_protocol():
        return AllPopularLocationsProtocol(
            cities=[{'title': 'Amsterdam', 'to': '/noord-holland/amsterdam'}],
            regions=[{'title': 'Noord-Holland', 'to': '/noord-holland'}],
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func',
        [
            (Read, '_get_seo_entity_protocol'),
            (ReadLocationSeo, '_get_location_seo_protocol'),
            (Listed, '_get_seo_entities_protocol'),
            (Listed, '_get_seo_city_venues_protocol'),
            (ListedLocationFaqs, '_get_location_faqs_protocol'),
            (ListedLocationSeoExtra, '_get_location_seo_extra_protocol'),
            (ListedPopularLocations, '_get_popular_locations_protocol'),
        ],
    )
    async def test_signals(self, signal_class, protocol_func):
        signal_ = signal_class()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, GraphOutroProtocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
