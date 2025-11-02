"""
backend.apps.payment.extractors.extracted_payment_token
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.payment.extractors.protocols import (
    ExtractedPaymentTokenProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedPaymentToken(Flowable):
    """
    IntroProtocol -> ( ExtractedPaymentToken ) -> ExtractedPaymentTokenProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedPaymentTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            parameters = await self._intro.request.post()
        except AttributeError as exc:
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            payment_token = parameters.get('id')
            if not payment_token:
                raise exceptions.RequestDataError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_text='Payment token is not specified',
                    error_meta={'request_parameters': parameters},
                )

        return ExtractedPaymentTokenProtocol(token=payment_token)
