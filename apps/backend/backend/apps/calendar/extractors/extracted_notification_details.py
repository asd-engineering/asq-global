"""
backend.apps.calendar.extractors.extracted_notification_details
"""

from pycronofy import Client

from backend.apps.base.protocols import IntroProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedNotificationDetailsProtocol,
)
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedNotificationDetails(Flowable):
    """
    IntroProtocol -> (
        ExtractedNotificationDetails
    ) -> ExtractedNotificationDetailsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedNotificationDetailsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request_headers = self._intro.request.headers
        hmac_sha256_header = request_headers.get('Cronofy-Hmac-Sha256')

        try:
            request_body_as_string = await self._intro.request.text()
            is_request_valid = self._validate_hmac(
                hmac_sha256_header, request_body_as_string
            )

            if not is_request_valid:
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_text=f'HMAC for calendar webhook verification is not valid: {hmac_sha256_header}',
                )
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        try:
            fields = await self._intro.request.json()
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        return ExtractedNotificationDetailsProtocol(
            notification_details=fields
        )

    @staticmethod
    def _validate_hmac(hmac_sha256: str, body: str) -> bool:
        """
        Verifies a HMAC from a push notification using the client secret.
        https://docs.cronofy.com/developers/push-notifications/authentication/
        """

        client = Client(
            client_id=settings.CRONOFY_CLIENT_ID,
            client_secret=settings.CRONOFY_CLIENT_SECRET,
            data_center=settings.CRONOFY_DATA_CENTER,
        )

        return client.hmac_valid(hmac_sha256, body)
