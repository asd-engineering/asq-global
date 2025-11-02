"""
backend.apps.space_category.extractors.extracted_space_categories_fields
"""

from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.apps.space_category.extractors.protocols import (
    ExtractedSpaceCategoriesFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSpaceCategoriesFields(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSpaceCategoriesFields )
        -> ExtractedSpaceCategoriesFieldsProtocol
    """

    # Inputs
    _intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpaceCategoriesFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """
        fields = self._intro.request.get('objects', [])
        return ExtractedSpaceCategoriesFieldsProtocol(
            space_category_fields=fields
        )


class ExtractedSpaceCategoriesFields_(Flowable):
    """
    IntroProtocol -> ( ExtractedSpaceCategoriesFields )
        -> ExtractedSpaceCategoriesFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedSpaceCategoriesFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            categories = fields.get('categories', [])
            return ExtractedSpaceCategoriesFieldsProtocol(
                space_category_fields=categories
            )
