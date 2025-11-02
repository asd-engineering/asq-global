"""
backend.apps.space_category.stores.bulk_created_space_categories
"""

from typing import Any, Dict

from asyncpg.exceptions import ForeignKeyViolationError
from buildpg import funcs
from buildpg import MultipleValues
from buildpg import Values

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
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


class BulkCreatedSpaceCategories(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ValidSpaceCategoriesFieldsProtocol -> ( BulkCreatedSpaceCategories ) ->
        SpaceCategoriesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/space_category/queries/bulk_created_space_categories.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _valid_space_categories_fields: ValidSpaceCategoriesFieldsProtocol

    async def output(self) -> SpaceCategoriesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space_categories = await self.run_query('fetch_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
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

        fields = self._valid_space_categories_fields.space_category_fields
        values = [
            Values(
                space_id=funcs.cast(self._extracted_space_id.space_id, 'int'),
                category_id=funcs.cast(category.category_id, 'int'),
                has_mandatory=funcs.cast(category.has_mandatory, 'boolean'),
            )
            for category in fields
        ]
        multiple_values = MultipleValues(*values)

        return {
            'values': multiple_values,
        }
