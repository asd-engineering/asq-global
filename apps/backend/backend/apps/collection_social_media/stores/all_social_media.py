"""
backend.apps.collection_social_media.stores.all_social_media
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionIdProtocol,
)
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


class AllCollectionSocialMedia(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCollectionIdProtocol -> ( AllCollectionSocialMedia ) -> AllCollectionSocialMediaProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/collection_social_media/queries/all_collection_social_media.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_collection_id: ExtractedCollectionIdProtocol

    async def output(self) -> AllCollectionSocialMediaProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            social_media = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return AllCollectionSocialMediaProtocol(
                social_media=[
                    CollectionSocialMediaModel(**media)
                    for media in social_media
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        collection_id = funcs.cast(
            self._extracted_collection_id.collection_id, 'int'
        )

        return {
            'collection_id': collection_id,
        }
