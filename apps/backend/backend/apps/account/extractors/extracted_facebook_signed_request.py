"""
backend.apps.account.extractors.extracted_facebook_signed_request
"""

from pydantic import ValidationError

from backend.apps.account.extractors.protocols import (
    ExtractedFacebookSignedRequestProtocol,
)
from backend.apps.base.protocols import IntroProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedFacebookSignedRequest(Flowable):
    """
    IntroProtocol -> (
        ExtractedFacebookSignedRequest
    ) -> ExtractedFacebookSignedRequestProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedFacebookSignedRequestProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            facebook_request_body = await self._intro.request.json()
            signed_request = facebook_request_body.get('signed_request', '')
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__, error_text=str(exc)
            ) from exc
        else:
            try:
                return ExtractedFacebookSignedRequestProtocol(
                    signed_request=signed_request
                )
            except ValidationError as exc:
                raise exceptions.JsonBadRequest(
                    entity=self.__class__.__name__,
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    error_text=str(exc),
                ) from exc
