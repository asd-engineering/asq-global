"""
backend.apps.space_service.stores.bulk_deleted_space_services
"""

from typing import Any, Dict

from buildpg import Values

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space_service.stores.protocols import (
    BulkDeletedSpaceServicesProtocol,
)
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServicesToDeleteIdsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkDeletedSpaceServices(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueServicesToDeleteIdsProtocol -> ( BulkDeletedSpaceServices ) ->
        BulkDeletedSpaceServicesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/space_service/queries/bulk_deleted_space_services.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_services_to_delete_ids: ExtractedVenueServicesToDeleteIdsProtocol

    async def output(self) -> BulkDeletedSpaceServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._extracted_venue_services_to_delete_ids.venue_services_to_delete_ids
        ):
            return BulkDeletedSpaceServicesProtocol(
                are_deleted=False, deleted_ids=[]
            )

        sql_values = self._prepare_sql_values()

        try:
            deleted_ids = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'service_ids': self._extracted_venue_services_to_delete_ids.venue_services_to_delete_ids
                },
            ) from exc
        else:
            if not deleted_ids or len(deleted_ids) != len(
                self._extracted_venue_services_to_delete_ids.venue_services_to_delete_ids
            ):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'service_ids': self._extracted_venue_services_to_delete_ids.venue_services_to_delete_ids
                    },
                )
            deleted_ids = [
                record['venue_service_id'] for record in deleted_ids
            ]
        return BulkDeletedSpaceServicesProtocol(
            are_deleted=True, deleted_ids=deleted_ids
        )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = Values(
            *self._extracted_venue_services_to_delete_ids.venue_services_to_delete_ids
        )

        return {
            'values': values,
        }
