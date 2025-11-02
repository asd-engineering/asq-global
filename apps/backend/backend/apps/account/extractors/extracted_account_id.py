"""
backend.apps.account.extractors.extracted_account_id
"""

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.reflow import Flowable


class ExtractedAccountId_(Flowable):
    """
    IntroProtocol -> ( ExtractedAccountId_ ) -> ExtractedAccountIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedAccountIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        # first check the URL parameters of the GET request
        account_id = self._intro.request.match_info.get('account_id')

        if not account_id:
            # check the POST request body then
            try:
                request_body = await self._intro.request.model_dump_json()
                account_id = request_body.get('account_id')
            except Exception:
                account_id = None

        if not account_id:
            # check the request object
            account = self._intro.request.get('account')
            account_id = account.account_id if account else None

        return ExtractedAccountIdProtocol(account_id=account_id)


class ExtractedAccountId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedAccountId ) -> ExtractedAccountIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedAccountIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        account_id = (
            request.get('account_id')
            or context.get('account_id')
            or request.get('input', {}).get('account_id')
            or context.get('req')['account'].account_id
        )

        return ExtractedAccountIdProtocol(account_id=account_id)
