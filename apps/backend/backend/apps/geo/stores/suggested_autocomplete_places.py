"""
backend.apps.geo.stores.suggested_autocomplete_places
"""

import json

from googlemaps import Client

from backend.apps.geo.extractors.protocols import (
    ExtractedPlacesAutocompleteProtocol,
    ExtractedGoogleSessionTokenProtocol,
)
from backend.apps.geo.stores.protocols import SuggestedPlacesProtocol
from backend.apps.geo.types import PlacesStatusType
from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils.requests_mocks import MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST


class SuggestedAutocompletePlaces(Flowable):
    """
    ExtractedPlacesAutocompleteProtocol |
    ExtractedGoogleSessionTokenProtocol -> (
        SuggestedAutocompletePlaces
    ) -> SuggestedPlacesProtocol
    """

    # Inputs
    _extracted_google_session_token: ExtractedGoogleSessionTokenProtocol
    _extracted_places_autocomplete: ExtractedPlacesAutocompleteProtocol

    async def output(self) -> SuggestedPlacesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        autocomplete_request = (
            self._extracted_places_autocomplete.autocomplete_request
        )
        language = self._extracted_places_autocomplete.language
        google_session_token = (
            self._extracted_google_session_token.google_session_token
        )
        google_maps_client = Client(key=settings.GOOGLE_MAPS_API_KEY)
        cache = self._request.app['redis']
        cache_key = (
            f'suggestions_{language.value.lower()}: {autocomplete_request}'
        )
        cached_suggestions = await cache.get(cache_key)

        if cached_suggestions:
            suggested_places = (
                MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST
                if settings.MOCK_GOOGLE_MAPS_CLIENT_AUTOCOMPLETE_RESPONSE
                else json.loads(cached_suggestions)
            )
            return SuggestedPlacesProtocol(
                suggested_places=suggested_places, status=PlacesStatusType.OK
            )

        google_client_payload = {
            'input_text': autocomplete_request,
            # 'types': ['premise', 'street_address'],
            'types': ['geocode'],
            'session_token': google_session_token,
            'language': language.value.lower(),
            'components': {
                'country': 'nl'
            },  # Limit autocomplete results within The Netherlands only
        }

        try:
            suggested_places = (
                MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST
                if settings.MOCK_GOOGLE_MAPS_CLIENT_AUTOCOMPLETE_RESPONSE
                else google_maps_client.places_autocomplete(
                    **google_client_payload
                )
            )
            status = PlacesStatusType.OK
        except Exception as exc:
            logger.warning(
                f'Request to the Google Places API failed.\n{str(exc)}\n'
            )
            suggested_places = []
            status = PlacesStatusType.UNKNOWN_ERROR
        else:
            await cache.set(cache_key, json.dumps(suggested_places))
            await cache.expire(cache_key, 1209600)  # 14 days in seconds

        return SuggestedPlacesProtocol(
            suggested_places=suggested_places, status=status
        )
