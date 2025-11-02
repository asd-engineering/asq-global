"""
backend.apps.space_configuration.stores.bulk_updated_space_configurations
"""

from typing import Any, Dict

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


class BulkUpdatedSpaceConfigurations(Flowable, SQLReadingMixin):
    """
    ExtractedSpaceConfigurationFieldsProtocol |
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol -> (
        BulkUpdatedSpaceConfigurations
    ) -> SpaceConfigurationsProtocol
    """

    SQL_FILE_PATH: str = 'apps/space_configuration/queries/bulk_updated_space_configurations.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_configurations_fields: ExtractedSpaceConfigurationFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> SpaceConfigurationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._extracted_space_configurations_fields.space_configuration_fields
        ):
            return SpaceConfigurationsProtocol(space_configurations=[])

        sql_values = self._prepare_sql_values()

        try:
            space_configurations = await self.run_query(
                'fetch_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'space_id': self._extracted_space_id.space_id,
                    'fields': self._extracted_space_configurations_fields.space_configuration_fields,
                },
            ) from exc
        else:
            if not space_configurations:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'configuration_ids': configuration.configuration_id
                        for configuration in self._extracted_space_configurations_fields.space_configuration_fields
                    },
                )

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

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        values = [
            Values(
                is_default=funcs.cast(configuration.is_default, 'bool'),
                configuration_price=funcs.cast(
                    configuration.configuration_price, 'float'
                ),
                min_guests=funcs.cast(configuration.min_guests, 'int'),
                max_guests=funcs.cast(configuration.max_guests, 'int'),
                configuration_id=funcs.cast(
                    configuration.configuration_id, 'int'
                ),
            )
            for configuration in self._extracted_space_configurations_fields.space_configuration_fields
        ]
        multiple_values = MultipleValues(*values)

        return {
            'space_id': space_id,
            'values': multiple_values,
        }
