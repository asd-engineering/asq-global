"""
backend.apps.space.stores.removed_favorite_space
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from buildpg import funcs

from backend.apps.base.protocols import GraphOutroProtocol
from backend.reflow import Flowable
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.utils import exceptions


class RemovedFavoriteSpace(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedAccountIdProtocol |
    ExtractedSpaceIdProtocol -> ( RemovedFavoriteSpace ) -> GraphOutroProtocol
    """

    SQL_FILE_PATH = 'apps/space/queries/removed_favorite_space.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            result = await self.run_query('fetchval_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={
                    'space_id': self._extracted_space_id.space_id,
                    'account_id': self._extracted_account_id.account_id,
                },
                error_text=str(exc),
            ) from exc
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'space_id': self._extracted_space_id.space_id},
            ) from exc
        else:
            if result is None:
                raise exceptions.ConflictStateError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity='space',
                    error_key='space.not_favorite',
                    error_text='Space is not present in favorites',
                    error_meta={
                        'space_id': self._extracted_space_id.space_id,
                        'account_id': self._extracted_account_id.account_id,
                    },
                )
            return GraphOutroProtocol(response={'result': 'OK'}, is_ready=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'account_id': account_id,
            'space_id': space_id,
        }
