"""
backend.apps.coc.stores.specific_coc_record
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.coc.extractors.protocols import ExtractedKvkIdProtocol
from backend.apps.coc.models import CoCModel
from backend.apps.coc.stores.protocols import CocDataProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificCocRecord(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedKvkIdProtocol -> ( SpecificCocRecord ) -> CocDataProtocol
    """

    SQL_FILE_PATH: str = 'apps/coc/queries/specific_coc_record.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_kvk_id: ExtractedKvkIdProtocol

    async def output(self) -> CocDataProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            coc = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if coc is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'kvk_id': self._extracted_kvk_id.kvk_id},
                )
            return CocDataProtocol(coc_data=CoCModel(**coc) if coc else None)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('c.coc') == funcs.cast(
            self._extracted_kvk_id.kvk_id, 'varchar'
        )

        return {
            'where': where_clause,
        }
