"""
backend.apps.space_category.validators.valid_space_categories_fields
"""

from backend.apps.space_category.extractors.protocols import (
    ExtractedSpaceCategoriesFieldsProtocol,
)
from backend.apps.space_category.validators.models import (
    SpaceCategoryInputModel,
)
from backend.apps.space_category.validators.protocols import (
    ValidSpaceCategoriesFieldsProtocol,
)
from backend.reflow import Flowable


class ValidSpaceCategoriesFields(Flowable):
    """
    ExtractedSpaceCategoriesFieldsProtocol -> ( ValidSpaceCategoriesFields ) ->
        ValidCategoriesIdsProtocol
    """

    # Inputs
    _fields: ExtractedSpaceCategoriesFieldsProtocol

    async def output(self) -> ValidSpaceCategoriesFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        return ValidSpaceCategoriesFieldsProtocol(
            space_category_fields=[
                SpaceCategoryInputModel.model_validate(field)
                for field in self._fields.space_category_fields
            ]
        )
