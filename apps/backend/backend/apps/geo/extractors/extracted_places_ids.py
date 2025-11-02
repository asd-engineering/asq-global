"""
backend.apps.geo.extractors.extracted_places_ids
"""

from json.decoder import JSONDecodeError

from backend.apps.base.protocols import IntroProtocol, GraphIntroProtocol
from backend.apps.geo.extractors.protocols import ExtractedPlacesIdsProtocol
from backend.reflow import Flowable


class ExtractedPlacesIds(Flowable):
    """
    IntroProtocol -> ( ExtractedPlacesIds ) -> ExtractedPlacesIdsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedPlacesIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except (AttributeError, JSONDecodeError, TypeError):
            fields = {}

        place_id_in_path = self._intro.request.match_info.get('place_id')
        finance_place_id_in_path = self._intro.request.match_info.get(
            'finance_place_id'
        )

        place_id = place_id_in_path or fields.get('place_id')
        finance_place_id = finance_place_id_in_path or fields.get(
            'finance_place_id'
        )

        return ExtractedPlacesIdsProtocol(
            place_id=place_id, finance_place_id=finance_place_id
        )


class ExtractedPlaceId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedPlaceId ) -> ExtractedPlacesIdsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedPlacesIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request

        place_id = request.get('place_id')
        return ExtractedPlacesIdsProtocol(
            place_id=place_id, finance_place_id=None
        )
