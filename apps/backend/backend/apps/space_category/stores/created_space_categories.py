"""
backend.apps.space_category.stores.created_categories
"""

from typing import Any, Dict

from buildpg import MultipleValues
from buildpg import Values

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.space_category.models import SpaceCategoryModel
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)
from backend.apps.space_category.validators.protocols import (
    ValidSpaceCategoriesFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedSpaceCategories(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    SpaceProtocol |
    ValidSpaceCategoriesFieldsProtocol -> (
        CreatedSpaceCategories
    ) -> SpaceCategoriesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/space_category/queries/created_space_categories.sql'
    )

    # Inputs
    _created_space: SpaceProtocol
    _db_connected: DBConnectedProtocol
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

        values = [
            Values(
                space_id=self._created_space.space.space_id,
                category_id=category_field.category_id,
                has_mandatory=category_field.has_mandatory,
            )
            for category_field in self._valid_space_categories_fields.space_category_fields
        ]
        multiple_values = MultipleValues(*values)

        return {
            'values': multiple_values,
        }
