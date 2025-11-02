"""
backend.apps.account.extractors.extracted_websockets
"""

from backend.apps.account.extractors.protocols import (
    ExtractedWebsocketsProtocol,
)
from backend.apps.base.protocols import IntroProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedWebsockets(Flowable):
    """
    IntroProtocol -> ( ExtractedWebsockets ) -> WebsocketsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedWebsocketsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            websockets = self._intro.request.app['websockets']
        except KeyError as exc:
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ExtractedWebsocketsProtocol(websockets=websockets)
