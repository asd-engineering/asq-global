"""
backend.apps.space_configuration.stores.bulk_created_space_configurations
"""

from typing import Any, Dict

from asyncpg.exceptions import ForeignKeyViolationError
from buildpg import Values, MultipleValues, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_configuration.models import SpaceConfigurationModel
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
)
from backend.apps.space_configuration.extractors.protocols import (
    ExtractedSpaceConfigurationFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkCreatedSpaceConfigurations(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceConfigurationFieldsProtocol |
    ExtractedSpaceIdProtocol -> (
        BulkCreatedSpaceConfigurations
    ) -> SpaceConfigurationsProtocol
    """

    SQL_FILE_PATH: str = 'apps/space_configuration/queries/bulk_created_space_configurations.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_configurations_fields: ExtractedSpaceConfigurationFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> SpaceConfigurationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space_configurations = await self.run_query(
                'fetch_b', **sql_values
            )
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpaceConfigurationsProtocol(
                space_configurations=[
                    SpaceConfigurationModel(**configuration)
                    for configuration in space_configurations
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        fields = (
            self._extracted_space_configurations_fields.space_configuration_fields
        )
        space_id = self._extracted_space_id.space_id

        values = [
            Values(
                space_id=funcs.cast(space_id, 'int'),
                is_default=funcs.cast(configuration.is_default, 'bool'),
                configuration_id=funcs.cast(
                    configuration.configuration_id, 'int'
                ),
                configuration_price=funcs.cast(
                    configuration.configuration_price, 'float'
                ),
                min_guests=funcs.cast(configuration.min_guests, 'int'),
                max_guests=funcs.cast(configuration.max_guests, 'int'),
            )
            for configuration in fields
        ]
        multiple_values = MultipleValues(*values)

        return {
            'values': multiple_values,
        }
