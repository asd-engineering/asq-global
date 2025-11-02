"""
backend.apps.collection.extractors.extracted_collection_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionIdProtocol,
)
from backend.reflow import Flowable


class ExtractedCollectionId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedCollectionId ) -> ExtractedCollectionIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCollectionIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        collection_id = (
            request.get('collection_id')
            or context.get('collection_id')
            or request.get('input', {}).get('collection_id')
        )

        return ExtractedCollectionIdProtocol(collection_id=collection_id)
