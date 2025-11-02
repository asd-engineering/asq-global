"""
backend.tests.geo.test_signals
"""

import pytest

from backend.apps.base.protocols import (
    OutroProtocol,
    GraphOutroProtocol,
)
from backend.apps.geo.models import GeoModel
from backend.apps.geo.signals.place_autocomplete import PlaceAutocompleteSignal
from backend.apps.geo.signals.read import (
    Read,
    ReadPlaceInfo,
    ReadGeocode,
)
from backend.apps.geo.signals.read_ import Read_
from backend.apps.geo.stores.protocols import (
    GeoProtocol,
    SuggestedPlacesProtocol,
    FetchedPlacesInfoProtocol,
    FetchedGeocodeProtocol,
)
from backend.apps.geo.types import PlacesStatusType
from backend.utils.requests_mocks import (
    MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
)


@pytest.mark.asyncio
class TestSignals:
    _record = {
        'geo_id': 4,
        'place_id': 'tC4WOS',
        'longitude': 8.112109545537573,
        'latitude': 3.3703874767248028,
        'city': 'chaZwHi7xy',
        'street': 'r8J3GUb8o3QcGJiZ',
        'street_number': 'ByJcvWvHBAnJpp9',
        'region': 'qZNnWAhS71',
        'address': 'l',
        'postal_code': 'DWvEc9',
        'country_code': 'NL',
    }

    def specific_geo_protocol(self):
        return GeoProtocol(geo=GeoModel(**self._record))

    @staticmethod
    def suggested_places_protocol():
        return SuggestedPlacesProtocol(
            status=PlacesStatusType.OK, suggested_places=[{}]
        )

    @staticmethod
    def fetched_geocode_protocol():
        return FetchedGeocodeProtocol(
            geocode=[MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE]
        )

    @staticmethod
    def fetched_places_info_protocol():
        place_info = {
            'place_info': {
                'place_id': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'place_id'
                ],
                'longitude': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE[
                    'result'
                ]['geometry']['location']['lng'],
                'latitude': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'geometry'
                ]['location']['lat'],
                'city': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'address_components'
                ][3]['long_name'],
                'street': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'address_components'
                ][1]['long_name'],
                'street_number': (
                    MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                        'address_components'
                    ][0]['long_name']
                ),
                'region': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'address_components'
                ][4]['long_name'],
                'address': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'formatted_address'
                ],
                'postal_code': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE[
                    'result'
                ]['address_components'][7]['long_name'],
            },
            'raw': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
        }
        return FetchedPlacesInfoProtocol(
            place_info=place_info,
            finance_place_info=place_info,
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Read_, 'specific_geo_protocol', OutroProtocol),
            (Read, 'specific_geo_protocol', GraphOutroProtocol),
            (
                ReadPlaceInfo,
                'fetched_places_info_protocol',
                GraphOutroProtocol,
            ),
            (ReadGeocode, 'fetched_geocode_protocol', GraphOutroProtocol),
            (
                PlaceAutocompleteSignal,
                'suggested_places_protocol',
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
        assert result.response is not None
        assert result.is_ready
