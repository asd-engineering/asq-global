"""
backend.apps.helpdesk.extractors.extracted_search_term
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.helpdesk.extractors.protocols import (
    ExtractedSearchTermProtocol,
)
from backend.reflow import Flowable


class ExtractedSearchTerm(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedSearchTerm
    ) -> ExtractedSearchTermProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSearchTermProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        search_term = (
            request.get('search_term')
            or context.get('search_term')
            or request.get('input', {}).get('search_term')
        )
        return ExtractedSearchTermProtocol(search_term=search_term)
