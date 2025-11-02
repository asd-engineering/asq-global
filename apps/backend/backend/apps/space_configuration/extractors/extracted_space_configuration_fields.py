"""
backend.apps.space_configuration.extractors.
extracted_space_configuration_fields
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_configuration.extractors.protocols import (
    ExtractedSpaceConfigurationFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSpaceConfigurationFields(Flowable, SQLReadingMixin):
    """
    GraphIntroProtocol |
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol -> ( ExtractedSpaceConfigurationFields ) ->
        ExtractedSpaceConfigurationFieldsProtocol
    """

    SQL_FILE_PATH: str = 'apps/space_configuration/queries/check_default_space_configurations.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpaceConfigurationFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            default_configuration_id = await self.run_query(
                'fetchval_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'space_id': self._extracted_space_id.space_id},
            ) from exc
        else:
            return ExtractedSpaceConfigurationFieldsProtocol(
                space_configuration_fields=self._intro.request.get(
                    'objects', []
                ),
                default_configuration_id=default_configuration_id,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'space_id': space_id,
        }
