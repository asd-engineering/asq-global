"""
backend.apps.geo.stores.fetched_geocode
"""

import json

from googlemaps import Client

from backend.apps.geo.extractors.protocols import (
    ExtractedPlacesAddressProtocol,
)
from backend.apps.geo.stores.protocols import FetchedGeocodeProtocol
from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.requests_mocks import (
    MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
)


class FetchedGeocode(Flowable):
    """
    ExtractedPlacesAddressProtocol -> (
        FetchedGeocode
    ) -> FetchedGeocodeProtocol
    """

    # Inputs
    _extracted_places_address: ExtractedPlacesAddressProtocol

    async def output(self) -> FetchedGeocodeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        address = self._extracted_places_address.address
        google_maps_client = Client(key=settings.GOOGLE_MAPS_API_KEY)
        cache = self._request.app['redis']
        cache_key = f'geocode: {address}'
        cached_geocodes = await cache.get(cache_key)

        if cached_geocodes:
            geocodes = json.loads(cached_geocodes)
            return FetchedGeocodeProtocol(geocode=geocodes)

        try:
            geocodes = (
                [MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result']]
                if settings.MOCK_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE
                else google_maps_client.geocode(
                    address=address,
                )
            )

        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                error_text=str(exc),
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_meta={'address': address},
            ) from exc
        else:
            await cache.set(cache_key, json.dumps(geocodes))
            await cache.expire(
                cache_key, settings.GOOGLE_CACHE_EXPIRATION_TIME
            )
            return FetchedGeocodeProtocol(geocode=geocodes)
