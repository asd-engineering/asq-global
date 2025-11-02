"""
backend.apps.tag.stores.all_tags
"""

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.tag.models import TagModel
from backend.apps.tag.stores.protocols import TagsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllTags(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( AllTags ) -> TagsProtocol
    """

    SQL_FILE_PATH: str = 'apps/tag/queries/all_tags.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> TagsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            tags = await self.run_query('fetch_b')
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return TagsProtocol(tags=[TagModel(**tag) for tag in tags])
