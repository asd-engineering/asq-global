"""
backend.apps.space_configuration.stores.all_space_configurations
"""

from typing import Any, Dict

from asyncpg.exceptions import NoDataFoundError
from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_configuration.models import SpaceConfigurationModel
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class AllSpaceConfigurations(Flowable, SQLReadingMixin):
    """
    ExtractedSpaceIdProtocol |
    DBConnectedProtocol -> ( AllSpaceConfigurations ) ->
        SpaceConfigurationsProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/space_configuration/queries/all_space_configurations.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    # States
    _only_advertised_prices: bool

    def __init__(self, only_advertised_prices: bool = False):
        """
        Instance init. Set if the configuration prices must include service fee or not.
        """

        super().__init__()
        self._only_advertised_prices = only_advertised_prices

    async def output(self) -> SpaceConfigurationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space_configurations = await self.run_query(
                'fetch_b', **sql_values
            )
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'space_id': self._extracted_space_id.space_id},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordReadingError(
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

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        only_advertised_prices = funcs.cast(
            self._only_advertised_prices, 'boolean'
        )

        return {
            'only_advertised_prices': only_advertised_prices,
            'space_id': space_id,
        }
