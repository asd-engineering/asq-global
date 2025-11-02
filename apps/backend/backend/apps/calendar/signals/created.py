"""
backend.apps.calendar.signals.created
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.calendar.stores.protocols import AuthCodeLinkProtocol
from backend.reflow import Flowable


class CreatedAuthCodeLinkSignal(Flowable):
    """
    AuthCodeLinkProtocol -> ( CreatedAuthCodeLinkSignal ) -> GraphOutroProtocol
    """

    # Inputs
    _auth_code_link: AuthCodeLinkProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = {'auth_code_link': str(self._auth_code_link.auth_code_link)}
        return GraphOutroProtocol(response=response, is_ready=True)
