"""
backend.apps.venue_service.stores.ensured_venue_service_id
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from asyncpg import NotNullViolationError
from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.system_service.extractors.protocols import (
    ExtractedSystemServiceIdProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_service.stores.protocols import (
    EnsuredVenueServiceIdProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class EnsuredVenueServiceId(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol |
    ExtractedSystemServiceIdProtocol -> (
        EnsuredVenueServiceId
    ) -> EnsuredVenueServiceIdProtocol
    """

    SQL_FILE_PATH = 'apps/venue_service/queries/ensured_venue_service_id.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol
    _extracted_system_service_id: ExtractedSystemServiceIdProtocol

    async def output(self) -> EnsuredVenueServiceIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            venue_service_id = await self.run_query('fetchval_b', **sql_values)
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
            return EnsuredVenueServiceIdProtocol(
                venue_service_id=venue_service_id
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')
        system_service_id = funcs.cast(
            self._extracted_system_service_id.system_service_id, 'int'
        )

        return {
            'system_service_id': system_service_id,
            'venue_id': venue_id,
        }
