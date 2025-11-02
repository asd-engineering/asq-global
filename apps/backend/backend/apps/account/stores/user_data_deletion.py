"""
backend.apps.account.stores.user_data_deletion
"""

import base64
import hashlib
import hmac
import json
import time
from typing import Any, Dict

from backend.apps.account.extractors.protocols import (
    ExtractedFacebookSignedRequestProtocol,
)
from backend.apps.account.stores.protocols import UserDataDeletionProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class UserDataDeletion(Flowable, SQLReadingMixin):
    """
    ExtractedFacebookSignedRequestProtocol -> (
        UserDataDeletion
    ) -> UserDataDeletionProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/registered_account.sql'

    # Inputs
    _extracted_facebook_request: ExtractedFacebookSignedRequestProtocol

    async def output(self) -> UserDataDeletionProtocol:
        """
        Producing strongly typed output for other step-components
        """

        facebook_user_id = self._validate()

        # TODO: How to delete user account preserving all the related entities (any 'is_deleted` flag needed)?
        # TODO: Implement real user data deletion
        # Possible solution is:
        # 1. Get the user facebook ID
        # 2. Find the account record which has this ID in the social_network column
        # 3. Make something that will disable the account

        generated_confirmation_code = self._generate_confirmation_code(
            facebook_user_id
        )
        confirmation_url = f'{settings.SITE_URL}/user-deletion-status/{generated_confirmation_code}'

        return UserDataDeletionProtocol(
            url=confirmation_url, confirmation_code=generated_confirmation_code
        )

    def _validate(self) -> str:
        """
        Validate step-component inputs
        """

        signed_data = self._parse_signed_request(
            self._extracted_facebook_request.signed_request
        )
        facebook_user_id = signed_data.get('user_id')
        if not facebook_user_id:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text='No user_id found in the parsed signed request from Facebook',
            )

        return facebook_user_id

    @staticmethod
    def _generate_confirmation_code(user_id: str) -> str:
        """
        Generate 8-digit confirmation code for the Facebook user data deletion callback response.
        """

        return hashlib.sha512(f'{user_id}:{time.time()}'.encode()).hexdigest()[
            :9
        ]

    def _parse_signed_request(self, signed_request: str) -> Dict[str, Any]:
        """
        Parse a signed request, returning a dictionary describing its payload.
        https://github.com/jgorset/facepy/blob/367f0e6172e1323b1dc41169bd926e774e0fb0c7/facepy/signed_request.py#L92
        """

        application_secret_key = settings.FACEBOOK_APP_SECRET

        def decode(encoded):
            padding = '=' * (len(encoded) % 4)
            return base64.urlsafe_b64decode(encoded + padding)

        try:
            encoded_signature, encoded_payload = (
                str(string) for string in signed_request.split('.', 2)
            )
            signature = decode(encoded_signature)
            signed_request_data = json.loads(
                decode(encoded_payload).decode('utf-8')
            )
        except (TypeError, ValueError) as exc:
            raise exceptions.JsonBadRequest(
                error_text='Signed request had a corrupt payload',
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
            ) from exc

        if signed_request_data.get('algorithm', '').upper() != 'HMAC-SHA256':
            raise exceptions.JsonBadRequest(
                error_text='Signed request is using an unknown algorithm',
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
            )

        expected_signature = hmac.new(
            application_secret_key.encode('utf-8'),
            msg=encoded_payload.encode('utf-8'),
            digestmod=hashlib.sha256,
        ).digest()

        if signature != expected_signature:
            raise exceptions.JsonBadRequest(
                error_text='Signed request signature mismatch',
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
            )

        return signed_request_data
