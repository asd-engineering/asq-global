"""
backend.apps.role.stores.owner_role
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.role.models import RoleModel
from backend.apps.role.role_type import RoleType
from backend.apps.role.stores.protocols import RoleProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _OwnerRole(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        _OwnerRole
    ) -> RoleProtocol
    """

    SQL_FILE_PATH: str = 'apps/role/queries/specific_role_by_type.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> RoleProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        error_payload = sql_values.pop('error_payload')

        try:
            role = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if role is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={error_payload['key']: error_payload['value']},
                )
            return RoleProtocol(role=RoleModel(**role))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class OwnerRole(_OwnerRole):
    """
    DBConnectedProtocol -> (
        OwnerRole
    ) -> RoleProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        role_type = funcs.cast(RoleType.OWNER.value, 'roletype')

        return {
            'error_payload': {
                'key': 'role_type',
                'value': RoleType.OWNER.value,
            },
            'role_type': role_type,
        }


class VenueManagerRole(_OwnerRole):
    """
    DBConnectedProtocol -> (
        VenueMangerRole
    ) -> RoleProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        role_type = funcs.cast(RoleType.VENUE_MANAGER.value, 'roletype')

        return {
            'error_payload': {
                'key': 'role_type',
                'value': RoleType.OWNER.value,
            },
            'role_type': role_type,
        }
