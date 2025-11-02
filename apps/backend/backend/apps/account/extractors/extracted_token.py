"""
backend.apps.account.extractors.extracted_token
"""

from json import JSONDecodeError

from pydantic import ValidationError

from backend.apps.account.extractors.protocols import (
    ExtractedEmailTokenProtocol,
    ExtractedAccessTokenProtocol,
    ExtractedQueryAccessTokenProtocol,
    ExtractedTokenProtocol,
    ExtractedRefreshTokenProtocol,
)
from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedEmailToken(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedEmailToken ) -> ExtractedEmailTokenProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedEmailTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        # first check the request object
        email_token = request.get('email_token')

        if not email_token:
            # check the GraphQL context object
            email_token = context.get('email_token')

        if not email_token:
            # check request input object
            email_token = request.get('input', {}).get('email_token')

        return ExtractedEmailTokenProtocol(email_token=email_token)


class ExtractedAccessToken_(Flowable):
    """
    IntroProtocol -> ( ExtractedAccessToken_ ) -> ExtractedAccessTokenProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedAccessTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            if self._intro.request['access_token']:
                access_token = self._intro.request['access_token']
            else:
                raise exceptions.ApiPermissionError(entity='access')
        except (TypeError, ValueError, KeyError, AttributeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        return ExtractedAccessTokenProtocol(access_token=access_token)


class ExtractedAccessToken(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedAccessToken ) -> ExtractedAccessTokenProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedAccessTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        context = self._graph_intro.context

        # check the GraphQL context object
        token = context.get('req', {}).get('access_token')
        return ExtractedAccessTokenProtocol(access_token=token)


class ExtractedQueryAccessToken(Flowable):
    """
    IntroProtocol -> ( ExtractedQueryAccessToken ) -> ExtractedQueryAccessTokenProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedQueryAccessTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        token = self._intro.request.match_info.get('token')
        return ExtractedQueryAccessTokenProtocol(token=token)


class ExtractedQueryToken(Flowable):
    """
    IntroProtocol -> ( ExtractedQueryToken ) -> ExtractedTokenProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        token = self._intro.request.match_info.get('token')

        try:
            return ExtractedTokenProtocol(token=token)
        except ValidationError as exc:
            errors = exc.errors()
            for error in errors:
                if error.get('type') == 'value_error.token':
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                        entity='token',
                        error_key='token.validation',
                        error_meta={'token': token},
                    ) from exc
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity='token',
                error_meta={'token': token},
                error_text=str(exc),
                error_key='token.validation',
            ) from exc


class ExtractedRefreshToken(Flowable):
    """
    IntroProtocol -> ( ExtractedRefreshToken ) -> ExtractedRefreshTokenProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedRefreshTokenProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            request_body = await self._intro.request.json()
            token = request_body.get('token')
        except (AttributeError, TypeError, JSONDecodeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ExtractedRefreshTokenProtocol(token=token)
