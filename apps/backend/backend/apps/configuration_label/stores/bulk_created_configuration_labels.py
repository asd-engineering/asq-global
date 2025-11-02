"""
backend.apps.configuration_label.stores.bulk_created_configuration_labels
"""

from typing import Any, Dict

from asyncpg.exceptions import ForeignKeyViolationError
from buildpg import MultipleValues, Values

from backend.apps.configuration_label.models import ConfigurationLabelModel
from backend.apps.configuration_label.stores.protocols import (
    ConfigurationLabelsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.label.extractors.protocols import ExtractedLabelIdProtocol
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkCreatedConfigurationLabels(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedLabelIdProtocol |
    SpaceConfigurationsProtocol -> (
        BulkCreatedConfigurationLabels
    ) -> ConfigurationLabelsProtocol
    """

    SQL_FILE_PATH: str = 'apps/configuration_label/queries/bulk_created_configuration_labels.sql'

    # Inputs
    _bulk_created_space_configurations: SpaceConfigurationsProtocol
    _db_connected: DBConnectedProtocol
    _extracted_label_id: ExtractedLabelIdProtocol

    async def output(self) -> ConfigurationLabelsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            configuration_labels = await self.run_query(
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
            return ConfigurationLabelsProtocol(
                configuration_labels=[
                    ConfigurationLabelModel(**label)
                    for label in configuration_labels
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = [
            Values(
                configuration_id=space_configuration.configuration_id,
                label_id=self._extracted_label_id.label_id,
            )
            for space_configuration in self._bulk_created_space_configurations.space_configurations
        ]
        multiple_values = MultipleValues(*values)

        return {
            'values': multiple_values,
        }
