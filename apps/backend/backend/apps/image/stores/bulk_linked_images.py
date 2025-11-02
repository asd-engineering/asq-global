"""
backend.apps.image.stores.linked_images
"""

from typing import Any, Dict

from asyncpg import NoDataFoundError
from buildpg import Values, funcs, MultipleValues

from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.image.extractors.protocols import (
    ExtractedImagesIdsProtocol,
    ExtractedImagesToUpdateIdsProtocol,
)
from backend.apps.image.models import ImageModel
from backend.apps.image.stores.protocols import ImagesProtocol
from backend.apps.image.types import ImageEntityTypes
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkLinkedImages(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol |
    ExtractedSpaceIdProtocol |
    CollectionProtocol |
    ExtractedImagesIdsProtocol -> ( BulkLinkedImages ) -> ImagesProtocol
    """

    SQL_FILE_PATH: str = 'apps/image/queries/bulk_linked_images.sql'

    # Inputs
    _collection: CollectionProtocol
    _db_connected: DBConnectedProtocol
    _extracted_images_ids: ExtractedImagesIdsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return (
            hasattr(self, '_db_connected')
            and hasattr(self, '_extracted_images_ids')
            and (
                hasattr(self, '_extracted_space_id')
                or hasattr(self, '_extracted_venue_id')
                or hasattr(self, '_collection')
            )
        )

    async def output(self) -> ImagesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()

        sql_values = self._prepare_sql_values()
        entity_id = sql_values.get('entity_id_raw')
        values = sql_values.get('values')

        if not values or not entity_id:
            return ImagesProtocol(images=[])

        try:
            images = await self.run_query('fetch_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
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

    def _validate(self):
        """
        Validate step-component inputs
        """

        image_ids = self._extracted_images_ids.images_ids
        is_space_or_venue = hasattr(self, '_extracted_space_id') or hasattr(
            self, '_extracted_venue_id'
        )
        if len(image_ids) < 3 and is_space_or_venue:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text='Not enough images (must be 3 at least)',
                error_meta={
                    'image_ids': self._extracted_images_ids.images_ids
                },
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if hasattr(self, '_extracted_space_id'):
            entity_id = self._extracted_space_id.space_id
            entity_type = ImageEntityTypes.SPACE.value
        elif hasattr(self, '_collection'):
            entity_id = (
                self._collection.collection.collection_id
                if self._collection.collection
                else None
            )
            entity_type = ImageEntityTypes.ORGANISATION.value
        else:
            entity_id = self._extracted_venue_id.venue_id
            entity_type = ImageEntityTypes.VENUE.value
        entity_id_cast = funcs.cast(entity_id, 'int')
        entity_type = funcs.cast(entity_type, 'imageentitytypes')
        image_id_with_order = [
            Values(
                image_id=funcs.cast(image_id, 'int'),
                image_order=funcs.cast(i, 'int'),
            )
            for i, image_id in enumerate(self._extracted_images_ids.images_ids)
        ]
        if image_id_with_order:
            values = MultipleValues(*image_id_with_order)
        else:
            values = None

        return {
            'entity_id': entity_id_cast,
            'entity_id_raw': entity_id,
            'entity_type': entity_type,
            'values': values,
        }


class ConnectedUploadedImages(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedImagesToUpdateIdsProtocol -> ( ConnectedUploadedImages ) -> ImagesProtocol
    """

    SQL_FILE_PATH: str = 'apps/image/queries/bulk_linked_images.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_images_ids: ExtractedImagesToUpdateIdsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return (
            hasattr(self, '_db_connected')
            and hasattr(self, '_extracted_images_ids')
            and (
                hasattr(self, '_extracted_space_id')
                or hasattr(self, '_extracted_venue_id')
            )
        )

    async def output(self) -> ImagesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()

        sql_values = self._prepare_sql_values()
        image_id_with_order = sql_values.pop('image_id_with_order')

        if not image_id_with_order:
            return ImagesProtocol(images=[])

        try:
            images = await self.run_query('fetch_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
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

        if hasattr(self, '_extracted_space_id'):
            entity_id = self._extracted_space_id.space_id
            entity_type = ImageEntityTypes.SPACE.value
        else:
            entity_id = self._extracted_venue_id.venue_id
            entity_type = ImageEntityTypes.VENUE.value
        entity_id = funcs.cast(entity_id, 'int')
        entity_type = funcs.cast(entity_type, 'imageentitytypes')
        image_id_with_order = [
            Values(
                image_id=funcs.cast(image_id, 'int'),
                image_order=funcs.cast(i, 'int'),
            )
            for i, image_id in enumerate(self._extracted_images_ids.images_ids)
        ]
        if image_id_with_order:
            values = MultipleValues(*image_id_with_order)
        else:
            values = None

        return {
            'entity_id': entity_id,
            'entity_type': entity_type,
            'image_id_with_order': image_id_with_order,
            'values': values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        image_ids = self._extracted_images_ids.images_ids
        if len(image_ids) < 3:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text='Not enough images (must be 3 at least)',
                error_meta={
                    'image_ids': self._extracted_images_ids.images_ids
                },
            )
