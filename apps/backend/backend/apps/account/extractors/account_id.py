"""
backend.apps.account.extractors.account_id
"""

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.base.protocols import GraphIntroProtocol
from backend.reflow import Flowable


class AccountId(Flowable):
    """
    GraphIntroProtocol -> ( AccountId ) -> ExtractedAccountIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedAccountIdProtocol:
        """
        Producing strongly typed output for other step-components
        """
        account = self._graph_intro.context['req']['account']
        account_id = account.account_id if account else None
        return ExtractedAccountIdProtocol(account_id=account_id)
