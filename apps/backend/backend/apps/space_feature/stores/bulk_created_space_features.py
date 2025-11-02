"""
backend.apps.space_feature.stores.bulk_created_space_features
"""

from typing import Any, Dict

from asyncpg.exceptions import ForeignKeyViolationError, NoDataFoundError
from buildpg import funcs, Values, V

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsProtocol,
)
from backend.apps.feature.types import FeatureTypes
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_feature.models import SpaceFeatureModel
from backend.apps.space_feature.stores.protocols import SpaceFeaturesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkCreatedSpaceFeatures(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedFeatureIdsProtocol -> (
        BulkCreatedSpaceFeatures
    ) -> SpaceFeaturesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/space_feature/queries/bulk_created_space_features.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_feature_ids: ExtractedFeatureIdsProtocol

    async def output(self) -> SpaceFeaturesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space_features = await self.run_query('fetch_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text='Space not found',
                error_meta={'space_id': self._extracted_space_id.space_id},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if len(space_features) != len(
                self._extracted_feature_ids.feature_ids
            ):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_text='Features not found',
                )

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

        if self._extracted_feature_ids.feature_ids:
            where_clause = funcs.AND(
                V('f.feature_id').in_(
                    Values(*self._extracted_feature_ids.feature_ids)
                ),
                V('f.feature_type') == FeatureTypes.SPACE.value,
            )

        else:
            where_clause = V('false')

        return {
            'space_id': space_id,
            'where': where_clause,
        }
