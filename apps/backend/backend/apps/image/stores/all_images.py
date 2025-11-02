"""
backend.apps.image.stores.all_images
"""

from typing import Any, Dict

from asyncpg.exceptions import NoDataFoundError
from buildpg import V, funcs, clauses, Func

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.image.models import ImageModel
from backend.apps.image.stores.protocols import ImagesProtocol
from backend.apps.image.types import ImageEntityTypes
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllImages(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedVenueIdProtocol -> ( AllImages ) -> ImagesProtocol
    """

    SQL_FILE_PATH: str = 'apps/image/queries/all_images.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return hasattr(self, '_db_connected') and (
            hasattr(self, '_extracted_space_id')
            or hasattr(self, '_extracted_venue_id')
        )

    async def output(self) -> ImagesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            images = await self.run_query('fetch_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ImagesProtocol(
                images=[ImageModel(**image) for image in images]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        has_space_id = hasattr(self, '_extracted_space_id')
        has_venue_id = hasattr(self, '_extracted_venue_id')

        is_exist = (
            clauses.Select(
                Func(
                    'check_if_venue_exists',
                    self._extracted_venue_id.venue_id,
                )
            )
            if has_venue_id
            else clauses.Select(
                Func(
                    'check_if_space_exists',
                    self._extracted_space_id.space_id,
                )
            )
        )
        where_clause = funcs.AND(
            V('i.entity_id')
            == funcs.cast(
                self._extracted_space_id.space_id
                if has_space_id
                else self._extracted_venue_id.venue_id,
                'int',
            ),
            V('i.entity_type')
            == funcs.cast(
                ImageEntityTypes.SPACE.value
                if has_space_id
                else ImageEntityTypes.VENUE.value,
                'imageentitytypes',
            ),
        )

        return {
            'is_exist': is_exist,
            'where': where_clause,
        }
