"""
backend.apps.space_category.stores.updated_categories
"""

from typing import Any, Dict

from buildpg import funcs
from buildpg import MultipleValues
from buildpg import Values

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_category.models import SpaceCategoryModel
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)
from backend.apps.space_category.validators.protocols import (
    ValidSpaceCategoriesFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedSpaceCategories(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ValidSpaceCategoriesFieldsProtocol -> ( UpdatedSpaceCategories ) ->
        SpaceCategoriesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/space_category/queries/updated_space_categories.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _valid_space_categories_fields: ValidSpaceCategoriesFieldsProtocol

    async def output(self) -> SpaceCategoriesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._valid_space_categories_fields.space_category_fields:
            return SpaceCategoriesProtocol(space_categories=[])

        sql_values = self._prepare_sql_values()

        try:
            space_categories = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._valid_space_categories_fields.space_category_fields
                },
            ) from exc
        else:
            if len(space_categories) != len(
                self._valid_space_categories_fields.space_category_fields
            ):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                )

            return SpaceCategoriesProtocol(
                space_categories=[
                    SpaceCategoryModel(**category)
                    for category in space_categories
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        values = [
            Values(
                space_id=funcs.cast(space_id, 'int'),
                category_id=funcs.cast(category_field.category_id, 'int'),
                has_mandatory=funcs.cast(
                    category_field.has_mandatory, 'boolean'
                ),
            )
            for category_field in self._valid_space_categories_fields.space_category_fields
        ]
        multiple_values = MultipleValues(*values)

        return {
            'space_id': space_id,
            'values': multiple_values,
        }
