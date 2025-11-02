"""
backend.apps.chat.extractors.extracted_chat_event_name
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.chat.extractors.protocols import (
    ExtractedChatEventNameProtocol,
)
from backend.reflow import Flowable


class ExtractedChatEventName(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedChatEventName ) -> ExtractedChatEventNameProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedChatEventNameProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        event_name = (
            request.get('event_name')
            or context.get('event_name')
            or request.get('input', {}).get('event_name')
        )

        return ExtractedChatEventNameProtocol(event_name=event_name)
