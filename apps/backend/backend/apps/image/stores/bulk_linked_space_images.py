"""
backend.apps.image.stores.bulk_linked_space_images
"""

from typing import Any, Dict

from asyncpg import NoDataFoundError
from buildpg import Values, funcs, MultipleValues

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.image.models import ImageModel
from backend.apps.image.types import ImageEntityTypes
from backend.apps.image.extractors.protocols import ExtractedImagesIdsProtocol
from backend.apps.image.stores.protocols import ImagesProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkLinkedSpaceImages(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedImagesIdsProtocol -> ( BulkLinkedSpaceImages ) -> ImagesProtocol
    """

    SQL_FILE_PATH: str = 'apps/image/queries/bulk_linked_images.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_images_ids: ExtractedImagesIdsProtocol

    async def output(self) -> ImagesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_images_ids.images_ids:
            return ImagesProtocol(images=[])

        sql_values = self._prepare_sql_values()

        try:
            images = await self.run_query('fetch_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'space_id': self._extracted_space_id.space_id},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'image_ids': self._extracted_images_ids.images_ids
                },
            ) from exc
        else:
            if not images or (
                len(images) != len(self._extracted_images_ids.images_ids)
            ):
                raise exceptions.NotFoundError(
                    entity='image',
                    error_meta={
                        'image_ids': self._extracted_images_ids.images_ids
                    },
                )

            return ImagesProtocol(
                images=[ImageModel(**image) for image in images]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        entity_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        entity_type = funcs.cast(
            ImageEntityTypes.SPACE.value, 'imageentitytypes'
        )
        values = [
            Values(
                image_id=funcs.cast(image_id, 'int'),
                image_order=funcs.cast(None, 'int'),
            )
            for image_id in self._extracted_images_ids.images_ids
        ]
        multiple_values = MultipleValues(*values)

        return {
            'entity_id': entity_id,
            'entity_type': entity_type,
            'values': multiple_values,
        }
