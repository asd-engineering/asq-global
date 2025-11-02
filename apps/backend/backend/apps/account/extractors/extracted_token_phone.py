"""
backend.apps.account.extractors.extracted_token_phone
"""
from backend.apps.account.extractors.protocols import (
    ExtractedTokenProtocol,
    ExtractedTokenPhoneProtocol,
)
from backend.reflow import Flowable


class ExtractedTokenPhone(Flowable):
    """
    ExtractedTokenProtocol -> ( ExtractedTokenPhone ) -> ExtractedTokenPhoneProtocol
    """

    # Inputs
    _extracted_query_token: ExtractedTokenProtocol

    async def output(self) -> ExtractedTokenPhoneProtocol:
        """
        Producing strongly typed output for other step-components
        """

        token, phone = self._extracted_query_token.token.split(':')

        return ExtractedTokenPhoneProtocol(phone=phone)
