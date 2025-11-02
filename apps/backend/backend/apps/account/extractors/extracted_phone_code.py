"""
backend.apps.account.extractors.extracted_phone_code
"""

from backend.apps.account.extractors.protocols import PhoneCodeProtocol
from backend.apps.base.protocols import IntroProtocol
from backend.reflow import Flowable


class ExtractedPhoneCode(Flowable):
    """
    IntroProtocol -> ( ExtractedPhoneCode ) -> PhoneCodeProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> PhoneCodeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        verification_code = self._intro.request.match_info.get('code')
        return PhoneCodeProtocol(verification_code=verification_code)
