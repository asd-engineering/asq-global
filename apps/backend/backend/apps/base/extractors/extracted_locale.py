"""
backend.apps.base.extractors.extracted_locale
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.main import settings
from backend.reflow import Flowable


class ExtractedLocale(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedLocale
    ) -> ExtractedLocaleProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedLocaleProtocol:
        """
        Producing strongly typed output for other step-components
        """

        context = self._graph_intro.context
        web_request = context.req
        request_headers = web_request.headers
        locale = request_headers.get('X-Locale', settings.DEFAULT_LOCALE)
        return ExtractedLocaleProtocol(locale=locale)
