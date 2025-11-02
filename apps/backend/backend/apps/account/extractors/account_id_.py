"""
backend.apps.account.extractors.account_id_
"""

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.base.protocols import IntroProtocol
from backend.reflow import Flowable


class AccountId_(Flowable):
    """
    IntroProtocol -> ( AccountId_ ) -> ExtractedAccountIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedAccountIdProtocol:
        """
        Producing strongly typed output for other step-components
        """
        account = self._intro.request.get('account')

        try:
            request_body = await self._intro.request.json()
        except Exception:
            request_body = {}

        account_id = (
            account.account_id if account else request_body.get('account_id')
        )
        return ExtractedAccountIdProtocol(account_id=account_id or 0)
