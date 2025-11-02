"""
backend.tests.venue_service.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_coro, make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import (
    IntroProtocol,
)
from backend.apps.system_service.types import (
    OrderItemTypes,
)
from backend.apps.venue_service.extractors.extracted_venue_service_id_ import (
    ExtractedVenueServiceId_,
)
from backend.apps.venue_service.extractors.extracted_venue_services import (
    ExtractedVenueServices,
)
from backend.apps.venue_service.extractors.extracted_venue_services_to_delete_ids import (
    ExtractedVenueServicesToDeleteIds,
)
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServiceIdProtocol,
    ExtractedVenueServicesToDeleteIdsProtocol,
    ExtractedVenueServicesToCreateProtocol,
    ExtractedVenueServicesToUpdateProtocol,
)
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestExtractedVenueServiceId:
    @staticmethod
    def _get_intro_protocol_get_method():
        req = make_mocked_request(
            'GET', '/', match_info={'venue_service_id': 1}
        )
        return IntroProtocol(request=req)

    @staticmethod
    def _get_intro_protocol_post_method():
        def json_():
            return {'venue_service_id': 1}

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    async def test_output_success_get_request(self):
        extracted_venue_service_id = ExtractedVenueServiceId_()

        intro_protocol = self._get_intro_protocol_get_method()
        extracted_venue_service_id.input(intro_protocol)
        assert extracted_venue_service_id.is_active()

        result = await extracted_venue_service_id.output()
        assert isinstance(result, ExtractedVenueServiceIdProtocol)
        assert result.venue_service_id

    async def test_output_success_post_request(self):
        extracted_venue_service_id = ExtractedVenueServiceId_()

        intro_protocol = self._get_intro_protocol_post_method()
        extracted_venue_service_id.input(intro_protocol)
        assert extracted_venue_service_id.is_active()

        result = await extracted_venue_service_id.output()
        assert isinstance(result, ExtractedVenueServiceIdProtocol)
        assert result.venue_service_id


@pytest.mark.asyncio
class TestExtractedVenueServicesCreate:
    _input = [
        {
            'system_service_id': 1,
            'price': 0.0 or None,
            'vat_rate': 0,
            'description': 'UpJZruqlRzQ',
            'is_inventory_allowed': True,
            'is_on_demand': True,
            'is_enabled': True,
            'is_inventory_enabled': False,
            'max_inventory': 11,
            'order_type': OrderItemTypes.PER_HOUR.value,
        },
        {
            'system_service_id': 2,
            'price': 15.0 or None,
            'vat_rate': 21,
            'description': 'UpJZruqlRzQ',
            'is_inventory_allowed': True,
            'is_on_demand': True,
            'is_enabled': True,
            'is_inventory_enabled': True,
            'max_inventory': 11,
            'order_type': OrderItemTypes.STATIC.value,
        },
    ]

    def _get_intro_protocol(self, no_price_and_vat, bad_request):
        def json_():
            if no_price_and_vat:
                fields = self._input
                fields[0]['price'] = None
                fields[0]['vat_rate'] = None
                return {'venue_id': 1, 'venue_services': fields}
            elif bad_request:
                fields = self._input
                fields[0].pop('is_inventory_enabled')
                return {'venue_id': 1, 'venue_services': fields}
            else:
                return {'venue_id': 1, 'venue_services': self._input}

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'no_price_and_vat,bad_request,expected_error',
        [
            # Service price and VAT are provided
            (False, False, not_raises(ValidationError)),
            # Service price and VAT are not provided (free service)
            (True, False, not_raises(ValidationError)),
            # Required field is not provided
            (False, True, pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_venue_services_for_create(
        self, no_price_and_vat, bad_request, expected_error
    ):
        extractor = ExtractedVenueServices()

        intro_protocol = self._get_intro_protocol(
            no_price_and_vat, bad_request
        )
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()

            assert isinstance(result, ExtractedVenueServicesToCreateProtocol)
            assert result.venue_service_fields


@pytest.mark.asyncio
class TestExtractedVenueServicesUpdate:
    _input = [
        {
            'venue_service_id': 1,
            'price': 0.0 or None,
            'vat_rate': 0,
            'description': 'UpJZruqlRzQ',
            'is_inventory_allowed': True,
            'is_on_demand': True,
            'is_enabled': True,
            'is_mandatory': True,
            'is_inventory_enabled': False,
            'max_inventory': 11,
            'order_type': OrderItemTypes.PER_HOUR.value,
        },
        {
            'venue_service_id': 2,
            'price': 15.0 or None,
            'vat_rate': 21,
            'description': 'UpJZruqlRzQ',
            'is_inventory_allowed': True,
            'is_on_demand': True,
            'is_enabled': True,
            'is_inventory_enabled': True,
            'max_inventory': 11,
            'order_type': OrderItemTypes.STATIC.value,
        },
    ]

    def _get_intro_protocol(self, no_price_and_vat):
        def json_():
            if no_price_and_vat:
                fields = self._input
                fields[0]['price'] = None
                fields[0]['vat_rate'] = None
                return {'venue_id': 1, 'venue_services': fields}
            else:
                return {'venue_id': 1, 'venue_services': self._input}

        req = make_mocked_request('PATCH', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'no_price_and_vat,expected_error',
        [
            # Service price and VAT are provided
            (False, not_raises(ValidationError)),
            # Service price and VAT are not provided (free service)
            (True, not_raises(ValidationError)),
        ],
    )
    async def test_extracted_venue_services_for_update(
        self, no_price_and_vat, expected_error
    ):
        extractor = ExtractedVenueServices()

        intro_protocol = self._get_intro_protocol(no_price_and_vat)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()

            assert isinstance(result, ExtractedVenueServicesToUpdateProtocol)
            assert result.venue_service_fields


@pytest.mark.asyncio
class TestExtractedVenueServicesToDeleteIds:
    @staticmethod
    def _get_intro_protocol():
        def json_():
            return {'venue_services_to_delete_ids': [1, 2]}

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    async def test_output_success(self):
        extracted_venue_services_to_delete_ids = (
            ExtractedVenueServicesToDeleteIds()
        )

        intro_protocol = self._get_intro_protocol()
        extracted_venue_services_to_delete_ids.input(intro_protocol)
        assert extracted_venue_services_to_delete_ids.is_active()

        result = await extracted_venue_services_to_delete_ids.output()
        assert isinstance(result, ExtractedVenueServicesToDeleteIdsProtocol)
        assert result.venue_services_to_delete_ids
