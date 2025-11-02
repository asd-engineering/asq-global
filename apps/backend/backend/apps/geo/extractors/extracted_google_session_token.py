"""
backend.apps.geo.extractors.extracted_google_session_token
"""

from json import JSONDecodeError

from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.apps.geo.extractors.protocols import (
    ExtractedGoogleSessionTokenProtocol,
)
from backend.reflow import Flowable


class ExtractedGoogleSessionToken_(Flowable):
    """
    IntroProtocol -> ( ExtractedGoogleSessionToken_ ) -> ExtractedGoogleSessionTokenProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedGoogleSessionTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except (AttributeError, JSONDecodeError, TypeError):
            fields = {}

        token_in_path = self._intro.request.match_info.get(
            'google_session_token'
        )
        token = token_in_path or fields.get('google_session_token')

        return ExtractedGoogleSessionTokenProtocol(google_session_token=token)


class ExtractedGoogleSessionToken(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedGoogleSessionToken ) -> ExtractedGoogleSessionTokenProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedGoogleSessionTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request

        google_session_token = request.get('google_session_token')
        return ExtractedGoogleSessionTokenProtocol(
            google_session_token=google_session_token
        )
