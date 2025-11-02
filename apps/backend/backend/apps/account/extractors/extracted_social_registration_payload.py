"""
backend.apps.account.extractors.extracted_social_registration_payload
"""

from backend.apps.account.extractors.protocols import (
    ExtractedSocialRegistrationPayloadProtocol,
)
from backend.apps.account.validators.models import (
    SocialNetworkRegistrationInputModel,
)
from backend.apps.base.protocols import IntroProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSocialRegistrationPayload(Flowable):
    """
    IntroProtocol -> ( ExtractedSocialRegistrationPayload ) -> ExtractedSocialRegistrationPayloadProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedSocialRegistrationPayloadProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            request_body = await self._intro.request.json()
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ExtractedSocialRegistrationPayloadProtocol(
                registration_payload=SocialNetworkRegistrationInputModel.model_validate(
                    {
                        'account_state': request_body.get('account_state'),
                        'locale': request_body.get('locale'),
                        'token': request_body.get('token'),
                        'auth_flow': request_body.get('auth_flow'),
                    }
                )
            )
