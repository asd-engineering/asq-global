"""
backend.apps.space_configuration.stores.bulk_deleted_space_configurations
"""

from typing import Any, Dict

from asyncpg.exceptions import ForeignKeyViolationError
from buildpg import Values, funcs

from backend.apps.configuration.extractors.protocols import (
    ExtractedConfigurationIdsToDeleteProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_configuration.stores.protocols import (
    BulkDeletedSpaceConfigurationsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkDeletedSpaceConfigurations(Flowable, SQLReadingMixin):
    """
    ExtractedConfigurationIdsToDeleteProtocol |
    ExtractedSpaceIdProtocol |
    DBConnectedProtocol -> (
        BulkDeletedSpaceConfigurations
    ) -> BulkDeletedSpaceConfigurationsProtocol
    """

    SQL_FILE_PATH: str = 'apps/space_configuration/queries/bulk_deleted_space_configurations.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_configuration_ids_to_delete: ExtractedConfigurationIdsToDeleteProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> BulkDeletedSpaceConfigurationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._extracted_configuration_ids_to_delete.configuration_ids_to_delete
        ):
            return BulkDeletedSpaceConfigurationsProtocol(are_deleted=False)

        sql_values = self._prepare_sql_values()

        try:
            result = await self.run_query('fetchval_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'configuration_ids_to_delete': (
                        self._extracted_configuration_ids_to_delete.configuration_ids_to_delete
                    ),
                },
            ) from exc
        else:
            if not result:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'configuration_ids': self._extracted_configuration_ids_to_delete.configuration_ids_to_delete
                    },
                )

            return BulkDeletedSpaceConfigurationsProtocol(are_deleted=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        values = Values(
            *self._extracted_configuration_ids_to_delete.configuration_ids_to_delete
        )

        return {
            'space_id': space_id,
            'values': values,
        }
