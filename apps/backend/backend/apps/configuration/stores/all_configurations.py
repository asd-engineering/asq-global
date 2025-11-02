"""
backend.apps.configuration.stores.all_configurations
"""

from backend.apps.configuration.models import ConfigurationModel
from backend.apps.configuration.stores.protocols import ConfigurationsProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllConfigurations(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( AllConfigurations ) -> ConfigurationsProtocol
    """

    SQL_FILE_PATH: str = 'apps/configuration/queries/all_configurations.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> ConfigurationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            configurations = await self.run_query('fetch_b', **{})
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ConfigurationsProtocol(
                configurations=[
                    ConfigurationModel(**configuration)
                    for configuration in configurations
                ]
            )
