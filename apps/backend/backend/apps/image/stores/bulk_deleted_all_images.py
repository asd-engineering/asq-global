"""
backend.apps.image.stores.bulk_deleted_all_images
"""

from typing import Any, Dict

from buildpg import V, funcs, Values

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.image.extractors.protocols import (
    ExtractedImagesToDeleteIdsProtocol,
)
from backend.apps.image.stores.protocols import BulkDeletedImagesProtocol
from backend.apps.image.types import ImageEntityTypes
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkDeletedAllImages(Flowable, SQLReadingMixin):
    """
    ExtractedImagesToDeleteIdsProtocol |
    DBConnectedProtocol |
    ExtractedVenueIdProtocol |
    ExtractedSpaceIdProtocol |
        -> ( BulkDeletedAllImages ) -> BulkDeletedImagesProtocol
    """

    SQL_FILE_PATH: str = 'apps/image/queries/bulk_deleted_images.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol
    _images_to_delete_ids: ExtractedImagesToDeleteIdsProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return (
            hasattr(self, '_images_to_delete_ids')
            and hasattr(self, '_db_connected')
            and (
                hasattr(self, '_extracted_space_id')
                or hasattr(self, '_extracted_venue_id')
            )
        )

    async def output(self) -> BulkDeletedImagesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._images_to_delete_ids.images_to_delete_ids:
            return BulkDeletedImagesProtocol(images_to_delete_ids=[])

        sql_values = self._prepare_sql_values()

        try:
            images = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not images or (
                len(images)
                != len(self._images_to_delete_ids.images_to_delete_ids)
            ):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'image_ids': self._images_to_delete_ids.images_to_delete_ids
                    },
                )

            remaining_images_count = images[0].get('remaining_images')
            if len(images) == remaining_images_count:
                raise exceptions.ConflictStateError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity='image',
                    error_key='image.last_image',
                    error_text='At least one image must be left',
                    error_meta={
                        'entity_type': sql_values.get('entity_type'),
                        'entity_id': sql_values.get('entity_id'),
                    },
                )

            images_to_delete_ids = [
                str(image.get('image_id', '')) for image in images
            ]
            return BulkDeletedImagesProtocol(
                images_to_delete_ids=images_to_delete_ids
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if hasattr(self, '_extracted_space_id'):
            entity_id = self._extracted_space_id.space_id
            entity_type = ImageEntityTypes.SPACE.value
        else:
            entity_id = self._extracted_venue_id.venue_id
            entity_type = ImageEntityTypes.VENUE.value
        entity_id = funcs.cast(entity_id, 'int')
        entity_type = funcs.cast(entity_type, 'imageentitytypes')
        values = Values(*self._images_to_delete_ids.images_to_delete_ids)
        where_clause = V('image_id').in_(values)

        return {
            'entity_id': entity_id,
            'entity_type': entity_type,
            'where': where_clause,
        }
