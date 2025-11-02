"""
backend.apps.account.extractors.extracted_token_email
"""

import ast

from backend.apps.account.extractors.protocols import (
    ExtractedTokenEmailProtocol,
    ExtractedTokenProtocol,
)
from backend.reflow import Flowable


class ExtractedTokenEmail(Flowable):
    """
    ExtractedTokenProtocol -> ( ExtractedTokenEmail ) -> ExtractedTokenEmailProtocol
    """

    # Inputs
    _extracted_query_token: ExtractedTokenProtocol

    async def output(self) -> ExtractedTokenEmailProtocol:
        """
        Producing strongly typed output for other step-components
        """

        token, old_email, new_email = self._extracted_query_token.token.split(
            ':'
        )
        if old_email == 'None':
            old_email = ast.literal_eval(old_email)
        elif new_email == 'None':
            new_email = ast.literal_eval(new_email)

        return ExtractedTokenEmailProtocol(
            old_email=old_email, new_email=new_email
        )
