"""
backend.apps.category.stores.all_categories
"""

from backend.apps.category.models import CategoryModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.category.stores.protocols import CategoriesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllCategories(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol ->
        ( AllCategories ) -> CategoriesProtocol
    """

    SQL_FILE_PATH: str = 'apps/category/queries/all_categories.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> CategoriesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            categories = await self.run_query('fetch_b')
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return CategoriesProtocol(
                categories=[
                    CategoryModel(**category) for category in categories
                ]
            )
