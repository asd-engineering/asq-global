"""
backend.apps.space.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space.stores.protocols import (
    SpacesProtocol,
    CollectionSpacesProtocol,
    SpaceSeoExtraProtocol,
    SpaceFaqsProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    SpacesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _spaces: SpacesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [space.model_dump() for space in self._spaces.spaces]
        return GraphOutroProtocol(response=response, is_ready=True)


class CollectionSpacesListed(Flowable):
    """
    CollectionSpacesProtocol -> ( CollectionSpacesListed ) -> GraphOutroProtocol
    """

    # Inputs
    _spaces: CollectionSpacesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = {
            'result': [space.model_dump() for space in self._spaces.result],
            'page': self._spaces.page,
            'size': self._spaces.size,
            'total_pages': self._spaces.total_pages,
        }
        return GraphOutroProtocol(response=response, is_ready=True)


class ListedSpaceSeoExtra(Flowable):
    """
    SpaceSeoExtraProtocol -> ( ListedSpaceSeoExtra ) -> GraphOutroProtocol
    """

    # Inputs
    _seo_extra: SpaceSeoExtraProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            seo_extra.model_dump() for seo_extra in self._seo_extra.seo_extra
        ]
        return GraphOutroProtocol(response=response, is_ready=True)


class ListedSpaceFaqs(Flowable):
    """
    SpaceFaqsProtocol -> ( ListedSpaceFaqs ) -> GraphOutroProtocol
    """

    # Inputs
    _space_faqs: SpaceFaqsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [faq.model_dump() for faq in self._space_faqs.faqs]
        return GraphOutroProtocol(response=response, is_ready=True)
