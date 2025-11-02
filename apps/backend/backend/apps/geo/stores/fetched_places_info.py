"""
backend.apps.geo.stores.fetched_places_info
"""

import json
from typing import Any, Dict, List, Optional

from googlemaps import Client

from backend.apps.coc.extractors.extracted_organisation_address import (
    extract_organisation_address,
)
from backend.apps.coc.stores.protocols import CocDataProtocol
from backend.apps.geo.extractors.protocols import (
    ExtractedPlacesIdsProtocol,
    ExtractedGoogleSessionTokenProtocol,
)
from backend.apps.geo.stores.protocols import FetchedPlacesInfoProtocol
from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.requests_mocks import (
    MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
    MOCKED_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE,
)


class FetchedPlacesInfo(Flowable):
    """
    ExtractedPlacesIdsProtocol |
    CocDataProtocol |
    ExtractedGoogleSessionTokenProtocol -> (
        FetchedPlacesInfo
    ) -> FetchedPlacesInfoProtocol
    """

    # Inputs
    _extracted_google_session_token: ExtractedGoogleSessionTokenProtocol
    _extracted_places_ids: ExtractedPlacesIdsProtocol
    _coc_data: CocDataProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return (
            hasattr(self, '_extracted_places_ids')
            or hasattr(self, '_coc_data')
        ) and hasattr(self, '_extracted_google_session_token')

    async def output(self) -> FetchedPlacesInfoProtocol:
        """
        Producing strongly typed output for other step-components
        """

        place_info = finance_place_info = {}
        google_session_token = (
            self._extracted_google_session_token.google_session_token
        )
        google_maps_client = Client(key=settings.GOOGLE_MAPS_API_KEY)
        cache = self._request.app['redis']

        if hasattr(self, '_extracted_places_ids'):
            place_id = self._extracted_places_ids.place_id
            cache_key = f'place_id: {place_id}'
            if place_id:
                # cache lookup first
                cached_place_info = await cache.get(cache_key)
                if cached_place_info:
                    place_info = json.loads(cached_place_info)
                else:
                    # google request if no cached results
                    place_info = await self._get_place_info(
                        google_maps_client,
                        place_id,
                        cache_key,
                        google_session_token,
                    )

            finance_place_id = self._extracted_places_ids.finance_place_id
            if finance_place_id and place_id != finance_place_id:
                cache_key = f'finance_place_id: {finance_place_id}'

                # cache lookup first
                cached_finance_place_info = await cache.get(cache_key)
                if cached_finance_place_info:
                    finance_place_info = json.loads(cached_finance_place_info)
                else:
                    # google request if no cached results
                    finance_place_info = await self._get_place_info(
                        google_maps_client,
                        finance_place_id,
                        cache_key,
                        google_session_token,
                    )
            else:
                finance_place_info = place_info

        if hasattr(self, '_coc_data') and self._coc_data.coc_data is not None:
            organisation_address = extract_organisation_address(
                self._coc_data.coc_data.coc_json
            )
            cache_key = f'organisation_address: {organisation_address}'

            # cache lookup first
            cached_place_id = await cache.get(cache_key)
            if cached_place_id:
                place_id = json.loads(cached_place_id)
            else:
                # google request if no cached results
                place_id = await self._get_place_id(
                    google_maps_client, organisation_address, cache_key
                )

            # cache lookup first
            cache_key = f'place_id: {place_id}'
            cached_place_info = await cache.get(cache_key)
            if cached_place_info:
                place_info = json.loads(cached_place_info)
            else:
                # google request if no cached results
                place_info = await self._get_place_info(
                    google_maps_client,
                    place_id,
                    cache_key,
                    google_session_token=None,
                )

        return FetchedPlacesInfoProtocol(
            place_info=place_info, finance_place_info=finance_place_info
        )

    async def _get_place_id(
        self,
        client: Client,
        address: str,
        cache_key: str,
    ) -> str:
        """
        A Find Place request takes a text input, and returns a place ID. The text input can be any kind of Places data
        for example, a name, address, or phone number.
        https://developers.google.com/places/web-service/search
        """

        cache = self._request.app['redis']

        try:
            res_json = (
                MOCKED_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE
                if settings.MOCK_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE
                else client.find_place(
                    input=address,
                    input_type='textquery',
                    fields=['place_id'],
                    language='nl',
                )
            )

            candidates = res_json.get('candidates', [])
            place_id = candidates[0].get('place_id')
        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                error_text=str(exc),
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_meta={'address': address},
            ) from exc
        else:
            await cache.set(cache_key, json.dumps(place_id))
            await cache.expire(
                cache_key, settings.GOOGLE_CACHE_EXPIRATION_TIME
            )
            return place_id

    async def _get_place_info(
        self,
        client: Client,
        place_id: str,
        cache_key: str,
        google_session_token: Optional[str],
    ) -> Dict[str, Any]:
        """
        Comprehensive details for an individual place.
        https://developers.google.com/places/web-service/intro
        """

        cache = self._request.app['redis']

        try:
            res_json = (
                MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE
                if settings.MOCK_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE
                else client.place(
                    place_id=place_id,
                    fields=[
                        'formatted_address',
                        'geometry',
                        'address_component',
                        'place_id',
                    ],
                    session_token=google_session_token,
                    language='nl',
                )
            )

        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                error_text=str(exc),
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_meta={'place_id': place_id},
            ) from exc
        else:
            address_components = res_json.get('result', {}).get(
                'address_components', {}
            )
            geometry = res_json.get('result', {}).get('geometry', {})

            place_info = {
                'place_id': res_json.get('result', {}).get('place_id'),
                'longitude': geometry.get('location', {}).get('lng'),
                'latitude': geometry.get('location', {}).get('lat'),
                'city': await self._get_component(
                    address_components, 'locality'
                ),
                'street': await self._get_component(
                    address_components, 'route'
                ),
                'street_number': await self._get_component(
                    address_components, 'street_number'
                ),
                'region': await self._get_component(
                    address_components, 'administrative_area_level_1'
                ),
                'address': res_json.get('result', {}).get('formatted_address'),
                'postal_code': await self._get_component(
                    address_components, 'postal_code'
                ),
            }

            result = {'place_info': place_info, 'raw': res_json}
            await cache.set(cache_key, json.dumps(result))
            await cache.expire(
                cache_key, settings.GOOGLE_CACHE_EXPIRATION_TIME
            )
            return result

    @staticmethod
    async def _get_component(
        address_components: List[Dict[str, Any]], component_type: str
    ) -> str:
        return next(
            (
                address_component.get('long_name', '')
                for address_component in address_components
                if component_type in address_component.get('types', [])
            ),
            '',
        )
