"""
backend.apps.venue_feature.stores.bulk_deleted_venue_features
"""

from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.feature.validators.protocols import (
    ValidFeatureIdsToDeleteProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_feature.stores.protocols import (
    BulkDeletedVenueFeaturesProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkDeletedVenueFeatures(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ValidFeatureIdsToDeleteProtocol |
    ExtractedVenueIdProtocol -> ( BulkDeletedVenueFeatures )
        -> BulkDeletedVenueFeaturesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/venue_feature/queries/bulk_deleted_venue_features.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol
    _valid_feature_ids_to_delete: ValidFeatureIdsToDeleteProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return super().is_active() and bool(
            self._valid_feature_ids_to_delete.feature_ids_to_delete
        )

    async def output(self) -> BulkDeletedVenueFeaturesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            result = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'venue_id': self._extracted_venue_id.venue_id},
            ) from exc
        else:
            if not result or len(result) != len(
                self._valid_feature_ids_to_delete.feature_ids_to_delete
            ):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'feature_ids': self._valid_feature_ids_to_delete.feature_ids_to_delete,
                        'venue_id': self._extracted_venue_id.venue_id,
                    },
                )

            return BulkDeletedVenueFeaturesProtocol(are_deleted=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')
        values = Values(
            *self._valid_feature_ids_to_delete.feature_ids_to_delete
        )

        return {
            'values': values,
            'venue_id': venue_id,
        }
