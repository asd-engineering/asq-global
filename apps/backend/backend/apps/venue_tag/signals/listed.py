"""
backend.apps.venue_tag.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.venue_tag.stores.protocols import VenueTagsProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    VenueTagsProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_venue_tags: VenueTagsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            tag.model_dump() for tag in self._all_venue_tags.venue_tags
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
