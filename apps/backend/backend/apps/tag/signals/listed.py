"""
backend.apps.tag.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.tag.stores.protocols import TagsProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    TagsProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_tags: TagsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [tag.model_dump() for tag in self._all_tags.tags]
        return GraphOutroProtocol(response=response, is_ready=True)
