"""
backend.apps.space.stores.favored_space
"""

from typing import Any, Dict

from asyncpg import UniqueViolationError, ForeignKeyViolationError
from buildpg import funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.stores.protocols import FavoredSpaceProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class FavoredSpace(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedAccountIdProtocol |
    ExtractedSpaceIdProtocol -> ( FavoredSpace ) -> FavoredSpaceProtocol
    """

    SQL_FILE_PATH = 'apps/space/queries/favored_space.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> FavoredSpaceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            record = await self.run_query('fetchrow_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'space_id': self._extracted_space_id.space_id},
                error_text=str(exc),
            ) from exc
        except UniqueViolationError as exc:
            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity='space',
                error_key='space.already_in_favorites',
                error_text='Space is already in favorites',
                error_meta={
                    'space_id': self._extracted_space_id.space_id,
                    'account_id': self._extracted_account_id.account_id,
                },
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        return FavoredSpaceProtocol(**record)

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
