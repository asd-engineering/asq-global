"""
backend.apps.location.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.location.stores.protocols import (
    SeoEntitiesProtocol,
    SeoCityVenuesProtocol,
    LocationFaqsProtocol,
    LocationSeoExtraProtocol,
    AllPopularLocationsProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    SeoEntitiesProtocol |
    SeoCityVenuesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_seo_city_venues: SeoCityVenuesProtocol
    _all_seo_entities: SeoEntitiesProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return hasattr(self, '_all_seo_entities') or hasattr(
            self, '_all_seo_city_venues'
        )

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        protocol = (
            self._all_seo_entities
            if hasattr(self, '_all_seo_entities')
            else self._all_seo_city_venues
        )

        response = {
            'result': [record.model_dump() for record in protocol.result],
            'page': protocol.page,
            'size': protocol.size,
            'total_pages': protocol.total_pages,
        }
        return GraphOutroProtocol(response=response, is_ready=True)


class ListedLocationFaqs(Flowable):
    """
    LocationFaqsProtocol -> ( ListedLocationFaqs ) -> GraphOutroProtocol
    """

    # Inputs
    _location_faqs: LocationFaqsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [faq.model_dump() for faq in self._location_faqs.faqs]
        return GraphOutroProtocol(response=response, is_ready=True)


class ListedLocationSeoExtra(Flowable):
    """
    LocationSeoExtraProtocol -> ( ListedLocationSeoExtra ) -> GraphOutroProtocol
    """

    # Inputs
    _seo_extra: LocationSeoExtraProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            seo_extra.model_dump() for seo_extra in self._seo_extra.seo_extra
        ]
        return GraphOutroProtocol(response=response, is_ready=True)


class ListedPopularLocations(Flowable):
    """
    AllPopularLocationsProtocol -> ( ListedPopularLocations ) -> GraphOutroProtocol
    """

    # Inputs
    _popular_locations: AllPopularLocationsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = {
            'cities': self._popular_locations.cities,
            'regions': self._popular_locations.regions,
        }
        return GraphOutroProtocol(response=response, is_ready=True)
