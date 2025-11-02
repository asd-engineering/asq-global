"""
backend.apps.geo.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.geo.stores.protocols import (
    GeoProtocol,
    FetchedPlacesInfoProtocol,
    FetchedGeocodeProtocol,
)
from backend.reflow import Flowable


class Read(Flowable):
    """
    GeoProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _specific_geo: GeoProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._specific_geo.geo.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)


class ReadPlaceInfo(Flowable):
    """
    FetchedPlacesInfoProtocol -> ( ReadPlaceInfo ) -> GraphOutroProtocol
    """

    # Inputs
    _places_info: FetchedPlacesInfoProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._places_info.place_info.get('raw', {})
        return GraphOutroProtocol(response=response, is_ready=True)


class ReadGeocode(Flowable):
    """
    FetchedGeocodeProtocol -> ( ReadGeocode ) -> GraphOutroProtocol
    """

    # Inputs
    _geocode: FetchedGeocodeProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._geocode.geocode
        return GraphOutroProtocol(response=response, is_ready=True)
