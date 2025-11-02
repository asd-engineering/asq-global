"""
backend.apps.venue_feature.stores.bulk_created_venue_features
"""

from typing import Any, Dict

from asyncpg.exceptions import ForeignKeyViolationError
from asyncpg.exceptions import NotNullViolationError
from buildpg import Values, MultipleValues, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.feature.validators.protocols import ValidFeatureIdsProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_feature.models import VenueFeatureModel
from backend.apps.venue_feature.stores.protocols import VenueFeaturesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkCreatedVenueFeatures(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol |
    ValidFeatureIdsProtocol -> ( BulkCreatedVenueFeatures ) ->
        VenueFeaturesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/venue_feature/queries/bulk_created_venue_features.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol
    _valid_feature_ids: ValidFeatureIdsProtocol

    async def output(self) -> VenueFeaturesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            venue_features = await self.run_query('fetch_b', **sql_values)
        except (ForeignKeyViolationError, NotNullViolationError) as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not len(venue_features) or len(venue_features) != len(
                self._valid_feature_ids.feature_ids
            ):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'feature_ids': self._valid_feature_ids.feature_ids
                    },
                )

            return VenueFeaturesProtocol(
                venue_features=[
                    VenueFeatureModel(**feature) for feature in venue_features
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = [
            Values(
                venue_id=funcs.cast(self._extracted_venue_id.venue_id, 'int'),
                feature_id=funcs.cast(feature, 'int'),
            )
            for feature in self._valid_feature_ids.feature_ids
        ]
        multiple_values = MultipleValues(*values)

        return {
            'values': multiple_values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._extracted_venue_id.venue_id:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_meta={'venue_id': self._extracted_venue_id.venue_id},
                error_text='Venue ID is not provided',
            )
