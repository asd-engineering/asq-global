"""
backend.apps.image.stores.bulk_deleted_entity_images
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionIdProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.image.types import ImageEntityTypes
from backend.apps.image.stores.protocols import BulkDeletedImagesProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkDeletedEntityImages(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    VenueProtocol |
    ExtractedAccountIdProtocol |
    SpaceProtocol |
    ExtractedCollectionIdProtocol -> (
        BulkDeletedEntityImages
    ) -> BulkDeletedImagesProtocol
    """

    SQL_FILE_PATH: str = 'apps/image/queries/bulk_deleted_images.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol
    _extracted_collection_id: ExtractedCollectionIdProtocol
    _space: SpaceProtocol
    _venue: VenueProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return hasattr(self, '_db_connected') and (
            hasattr(self, '_venue')
            or hasattr(self, '_space')
            or hasattr(self, '_extracted_account_id')
            or hasattr(self, '_extracted_collection_id')
        )

    async def output(self) -> BulkDeletedImagesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if hasattr(self, '_venue'):
            entity_id = (
                self._venue.venue.venue_id if self._venue.venue else None
            )
            if not entity_id:
                return BulkDeletedImagesProtocol(images_to_delete_ids=[])
        elif hasattr(self, '_space'):
            entity_id = (
                self._space.space.space_id if self._space.space else None
            )
            if not entity_id:
                return BulkDeletedImagesProtocol(images_to_delete_ids=[])

        sql_values = self._prepare_sql_values()

        try:
            records = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            # create a list of image IDs and filter None values
            images_to_delete_ids = [
                str(image.get('image_id', ''))
                for image in records
                if image.get('image_id')
            ]
            return BulkDeletedImagesProtocol(
                images_to_delete_ids=images_to_delete_ids
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if hasattr(self, '_venue'):
            entity_id = (
                self._venue.venue.venue_id if self._venue.venue else None
            )
            entity_type = ImageEntityTypes.VENUE.value
        elif hasattr(self, '_space'):
            entity_id = (
                self._space.space.space_id if self._space.space else None
            )
            entity_type = ImageEntityTypes.SPACE.value
        elif hasattr(self, '_extracted_collection_id'):
            entity_id = self._extracted_collection_id.collection_id
            entity_type = ImageEntityTypes.ORGANISATION.value
        else:
            entity_id = self._extracted_account_id.account_id
            entity_type = ImageEntityTypes.ACCOUNT.value
        entity_id = funcs.cast(entity_id, 'int')
        entity_type = funcs.cast(entity_type, 'imageentitytypes')
        where_clause = funcs.cast(True, 'boolean')

        return {
            'entity_id': entity_id,
            'entity_type': entity_type,
            'where': where_clause,
        }
