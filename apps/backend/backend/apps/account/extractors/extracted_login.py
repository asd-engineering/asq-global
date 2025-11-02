"""
backend.apps.account.extractors.extracted_login
"""

from pydantic import ValidationError

from backend.apps.account.extractors.protocols import ExtractedLoginProtocol
from backend.apps.base.protocols import IntroProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedLogin(Flowable):
    """
    IntroProtocol -> (
        ExtractedLogin
    ) -> ExtractedLoginProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedLoginProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            req = await self._intro.request.json()
            login = req.get('login')
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            try:
                return ExtractedLoginProtocol(login=login)
            except ValidationError as exc:
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                    entity='phone',
                    error_key='phone.not_valid',
                    error_meta={'login': login},
                ) from exc
