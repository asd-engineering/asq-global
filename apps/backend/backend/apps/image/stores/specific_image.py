"""
backend.apps.image.stores.specific_image
"""
from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.image.extractors.protocols import ExtractedImageIdProtocol
from backend.apps.image.models import ImageModel
from backend.apps.image.stores.protocols import ImageProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificImage(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedImageIdProtocol -> ( SpecificImage ) ->
        ImageProtocol
    """

    SQL_FILE_PATH: str = 'apps/image/queries/specific_image.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_image_id: ExtractedImageIdProtocol

    async def output(self) -> ImageProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_image_id.image_id:
            return ImageProtocol(image=None)

        sql_values = self._prepare_sql_values()

        try:
            image = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if image is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'image_id': self._extracted_image_id.image_id},
                )

            return ImageProtocol(image=ImageModel(**image))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('i.image_id') == funcs.cast(
            self._extracted_image_id.image_id, 'int'
        )

        return {
            'where': where_clause,
        }
