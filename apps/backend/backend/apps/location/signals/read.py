"""
backend.apps.location.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.location.stores.protocols import (
    SeoCityVenuesProtocol,
    SeoEntityProtocol,
    LocationSeoProtocol,
)
from backend.reflow import Flowable


class Read(Flowable):
    """
    SeoEntityProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _seo_entity: SeoEntityProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._seo_entity.seo_entity.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)


class ReadLocationSeo(Flowable):
    """
    LocationSeoProtocol -> ( ReadLocationSeo ) -> GraphOutroProtocol
    """

    # Inputs
    _location_seo: LocationSeoProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._location_seo.seo.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)


class SeoEntityVenuesListed(Flowable):
    """
    SeoCityVenuesProtocol -> ( SeoEntityVenuesListed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_seo_city_venues: SeoCityVenuesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = {
            'result': [
                record.model_dump()
                for record in self._all_seo_city_venues.result
            ],
            'page': self._all_seo_city_venues.page,
            'size': self._all_seo_city_venues.size,
            'total_pages': self._all_seo_city_venues.total_pages,
        }
        return GraphOutroProtocol(response=response, is_ready=True)
