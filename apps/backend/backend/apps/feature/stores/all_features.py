"""
backend.apps.feature.stores.all_features
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.feature.models import FeatureModel
from backend.apps.feature.types import FeatureTypes
from backend.apps.feature.stores.protocols import FeaturesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _AllFeatures(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        _AllFeatures
    ) -> FeaturesProtocol
    """

    SQL_FILE_PATH: str = 'apps/feature/queries/all_features.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> FeaturesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            features = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return FeaturesProtocol(
                features=[FeatureModel(**feature) for feature in features]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class AllGlobalFeatures(_AllFeatures):
    """
    DBConnectedProtocol -> (
        AllGlobalFeatures
    ) -> FeaturesProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        feature_type = funcs.cast(FeatureTypes.GLOBAL.value, 'featuretypes')

        return {
            'feature_type': feature_type,
        }


class AllSpaceFeatures(_AllFeatures):
    """
    DBConnectedProtocol -> (
        AllSpaceFeatures
    ) -> FeaturesProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        feature_type = funcs.cast(FeatureTypes.SPACE.value, 'featuretypes')

        return {
            'feature_type': feature_type,
        }


class AllVenueFeatures(_AllFeatures):
    """
    DBConnectedProtocol -> (
        AllVenueFeatures
    ) -> FeaturesProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        feature_type = funcs.cast(FeatureTypes.VENUE.value, 'featuretypes')

        return {
            'feature_type': feature_type,
        }
