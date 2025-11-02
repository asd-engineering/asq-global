"""
backend.apps.collection_social_media.stores.created_social_media
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from buildpg import funcs, Values, MultipleValues

from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionFieldsProtocol,
)
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.collection_social_media.models import (
    CollectionSocialMediaModel,
)
from backend.apps.collection_social_media.stores.protocols import (
    AllCollectionSocialMediaProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedSocialMedia(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCollectionFieldsProtocol |
    CollectionProtocol -> ( CreatedSocialMedia ) -> AllCollectionSocialMediaProtocol
    """

    SQL_FILE_PATH: str = 'apps/collection_social_media/queries/created_collection_social_media.sql'

    # Inputs
    _collection: CollectionProtocol
    _db_connected: DBConnectedProtocol
    _extracted_collection_fields: ExtractedCollectionFieldsProtocol

    async def output(self) -> AllCollectionSocialMediaProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._extracted_collection_fields.collection_fields.social_media
            or not self._collection.collection
        ):
            return AllCollectionSocialMediaProtocol(social_media=[])

        sql_values = self._prepare_sql_values()

        try:
            all_social_media = await self.run_query('fetch_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._extracted_collection_fields.collection_fields.model_dump()
                },
            ) from exc
        else:
            return AllCollectionSocialMediaProtocol(
                social_media=[
                    CollectionSocialMediaModel(**media)
                    for media in all_social_media
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        collection_id = funcs.cast(
            self._collection.collection.collection_id, 'int'
        )
        values = [
            Values(
                social_media_id=funcs.cast(
                    social_media.social_media_id, 'int'
                ),
                social_media_link=funcs.cast(
                    social_media.social_media_link, 'varchar'
                ),
            )
            for social_media in self._extracted_collection_fields.collection_fields.social_media
        ]
        multiple_values = MultipleValues(*values)

        return {
            'collection_id': collection_id,
            'values': multiple_values,
        }
