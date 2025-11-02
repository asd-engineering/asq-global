"""
backend.apps.space.extractors.extracted_space_fields_
"""

from typing import Union

from pydantic import ValidationError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceFieldsProtocol,
    ExtractedSpaceUpdateFieldsProtocol,
)
from backend.apps.space.validators.models import (
    SpaceInputModel,
    SpaceUpdateInputModel,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSpaceFields_(Flowable):
    """
    IntroProtocol -> ( ExtractedSpaceFields ) -> ExtractedSpaceFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(
        self,
    ) -> Union[
        ExtractedSpaceFieldsProtocol, ExtractedSpaceUpdateFieldsProtocol
    ]:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
            is_partial = self._intro.request.method == 'PATCH'
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        if not fields:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text='Input data must not be empty',
            )

        try:
            if is_partial:
                return ExtractedSpaceUpdateFieldsProtocol(
                    space_fields=SpaceUpdateInputModel(**fields)
                )
            return ExtractedSpaceFieldsProtocol(
                space_fields=SpaceInputModel(**fields)
            )
        except ValidationError as exc:
            errors = exc.errors()
            for error in errors:
                if 'code_injection' in error.get('msg'):
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.VALIDATION,
                        entity=self.__class__.__name__,
                        error_key='code_injection',
                    ) from exc
                raise exc
