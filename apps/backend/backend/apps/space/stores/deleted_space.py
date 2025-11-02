"""
backend.apps.space.stores.deleted_space
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.role.role_type import RoleType
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import (
    SpaceProtocol,
)
from backend.apps.space.validators.protocols import AllowedDeletedSpaceProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class DeletedSpace(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    AllowedDeletedSpaceProtocol -> ( DeletedSpace ) ->
        SpaceProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/deleted_space.sql'

    # Inputs
    _allowed_deleted_space: AllowedDeletedSpaceProtocol
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> SpaceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            space = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'space_id': self._extracted_space_id.space_id},
            ) from exc
        else:
            if not space:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'space_id': self._extracted_space_id.space_id},
                )
            return SpaceProtocol(space=SpaceModel(**space))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'space_id': space_id,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        role_type = account.role_type
        if role_type != RoleType.OWNER.value:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='role_type.not_valid',
                error_text='Only user with role `OWNER` can delete the space',
                error_meta={'account_id': account.account_id},
            )

        is_deletion_allowed = self._allowed_deleted_space.is_allowed
        if not is_deletion_allowed:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='space.not_deletable',
                error_text='Space is not deletable',
                error_meta={'space_id': self._extracted_space_id.space_id},
            )
