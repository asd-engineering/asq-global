"""
backend.apps.space_feature.stores.all_space_features
"""

from typing import Any, Dict

from asyncpg.exceptions import NoDataFoundError
from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_feature.models import SpaceFeatureModel
from backend.apps.space_feature.stores.protocols import SpaceFeaturesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllSpaceFeatures(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol -> ( AllSpaceFeatures ) -> SpaceFeaturesProtocol
    """

    SQL_FILE_PATH: str = 'apps/space_feature/queries/all_space_features.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> SpaceFeaturesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space_features = await self.run_query('fetch_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'space_id': self._extracted_space_id.space_id},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpaceFeaturesProtocol(
                space_features=[
                    SpaceFeatureModel(**feature) for feature in space_features
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'space_id': space_id,
        }
