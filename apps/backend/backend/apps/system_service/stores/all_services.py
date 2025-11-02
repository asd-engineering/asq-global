"""
backend.apps.system_service.stores.all_services
"""

from typing import Any, Dict

from buildpg import V

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.system_service.models import BaseSystemServiceModel
from backend.apps.system_service.stores.protocols import SystemServicesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _AllServices(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( _AllServices ) -> SystemServicesProtocol
    """

    SQL_FILE_PATH: str = 'apps/system_service/queries/all_system_services.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> SystemServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            system_services = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SystemServicesProtocol(
                system_services=[
                    BaseSystemServiceModel(**service)
                    for service in system_services
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class AllSpaceServices(_AllServices):
    """
    DBConnectedProtocol -> ( AllSpaceServices ) -> SystemServicesProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('ss.is_space').is_(V('true'))

        return {
            'where': where_clause,
        }


class AllVenueServices(_AllServices):
    """
    DBConnectedProtocol -> ( AllVenueServices ) -> SystemServicesProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('ss.is_venue').is_(V('true'))

        return {
            'where': where_clause,
        }
