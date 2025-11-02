"""
backend.apps.account.extractors.extracted_verification_method
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.account.extractors.protocols import (
    ExtractedVerificationMethodProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedVerificationMethod(Flowable):
    """
    IntroProtocol -> (
        ExtractedVerificationMethod
    ) -> ExtractedVerificationMethodProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedVerificationMethodProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            input_ = await self._intro.request.json()
            method = input_.get('method')
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        if method not in ('email', 'phone'):
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                entity=self.__class__.__name__,
                error_text='Login method must be one of `email` or `phone`',
            )

        return ExtractedVerificationMethodProtocol(method=method)
