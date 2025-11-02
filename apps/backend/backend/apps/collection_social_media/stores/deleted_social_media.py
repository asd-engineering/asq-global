"""
backend.apps.collection_social_media.stores.deleted_social_media
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from buildpg import funcs

from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionFieldsProtocol,
)
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.collection_social_media.stores.protocols import (
    AllCollectionSocialMediaProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class DeletedSocialMedia(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCollectionFieldsProtocol |
    CollectionProtocol -> ( DeletedSocialMedia ) -> AllCollectionSocialMediaProtocol
    """

    SQL_FILE_PATH: str = 'apps/collection_social_media/queries/deleted_collection_social_media.sql'

    # Inputs
    _collection: CollectionProtocol
    _db_connected: DBConnectedProtocol
    _extracted_collection_fields: ExtractedCollectionFieldsProtocol

    async def output(self) -> AllCollectionSocialMediaProtocol:
        """
        Producing strongly typed output for other step-components.

        Delete all active organisation social media if the social media array from the request is empty.
        Skip the component otherwise.
        """

        if self._extracted_collection_fields.collection_fields.social_media:
            return AllCollectionSocialMediaProtocol(social_media=[])

        sql_values = self._prepare_sql_values()

        try:
            await self.run_query('execute_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'collection_id': self._collection.collection.collection_id
                },
            ) from exc
        else:
            return AllCollectionSocialMediaProtocol(social_media=[])

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        collection_id = funcs.cast(
            self._collection.collection.collection_id, 'int'
        )

        return {
            'collection_id': collection_id,
        }
