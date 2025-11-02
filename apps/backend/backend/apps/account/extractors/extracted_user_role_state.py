"""
backend.apps.account.extractors.extracted_user_role_state
"""

from backend.apps.account.extractors.protocols import (
    ExtractedUserRoleStateProtocol,
)
from backend.apps.base.protocols import GraphIntroProtocol
from backend.reflow import Flowable


class ExtractedUserRoleState(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedUserRoleState
    ) -> ExtractedLoginProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedUserRoleStateProtocol:
        """
        Producing strongly typed output for other step-components
        """
        role_state = self._graph_intro.request.get('role_state')
        return ExtractedUserRoleStateProtocol(role_state=role_state)
