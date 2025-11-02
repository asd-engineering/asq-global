"""
backend.apps.image.stores.all_storage_images
"""

from typing import Any, Dict
from urllib.parse import urlparse

from buildpg import Values, V, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.image.extractors.protocols import (
    ExtractedImageFieldsProtocol,
    ExtractedImagesIdsProtocol,
)
from backend.apps.image.models import ImageModel
from backend.apps.image.stores.protocols import ImagesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllStorageImages(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedImageFieldsProtocol |
    ExtractedImagesIdsProtocol -> ( AllStorageImages ) -> ImagesProtocol
    """

    SQL_FILE_PATH: str = 'apps/image/queries/all_images.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_images_fields: ExtractedImageFieldsProtocol
    _extracted_images_ids: ExtractedImagesIdsProtocol

    async def output(self) -> ImagesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            images = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not images or len(images) != len(
                self._extracted_images_ids.images_ids
            ):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'image_ids': self._extracted_images_ids.images_ids
                    },
                )

            image_height = self._extracted_images_fields.image_fields.height
            image_width = self._extracted_images_fields.image_fields.width

            transform_str = ''
            if all([image_height, image_width]):
                transform_str = f'tr:w-{image_width},h-{image_height}/'

            transformed_images = []
            for image in images:
                image = dict(image)
                if transform_str:
                    try:
                        parsed_url = urlparse(image.get('image_url', ''))
                        _path, _name = parsed_url.path.rsplit('/', 1)
                        image['image_url'] = (
                            f'{parsed_url.scheme}://{parsed_url.netloc}{_path}/'
                            f'{transform_str}{_name}'
                        )
                    except ValueError:
                        pass

                    transformed_images.append(image)

            return ImagesProtocol(
                images=[ImageModel(**image) for image in transformed_images]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        is_exist = funcs.cast(True, 'boolean')
        values = Values(*self._extracted_images_ids.images_ids)
        where_clause = V('i.image_id').in_(values)

        return {
            'is_exist': is_exist,
            'values': values,
            'where': where_clause,
        }
