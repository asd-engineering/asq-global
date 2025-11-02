"""
backend.apps.space.stores.specific_space_seo_extra
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.models import SpaceSEOExtraModel
from backend.apps.space.stores.protocols import SpaceSeoExtraProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificSpaceSeoExtra(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedLocaleProtocol -> (
        SpecificSpaceSeoExtra
    ) -> SpaceSeoExtraProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/all_space_extra_seo.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> SpaceSeoExtraProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space_seo_extra = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'location_id': self._extracted_space_id.space_id,
                    'locale': self._extracted_locale.locale.value,
                },
            ) from exc
        else:
            return SpaceSeoExtraProtocol(
                seo_extra=[
                    SpaceSEOExtraModel(**seo_extra)
                    for seo_extra in space_seo_extra
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(self._extracted_locale.locale.lower(), 'varchar')
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        where_clause = funcs.AND(
            V('sse.language') == locale,
            V('sse.space_id') == space_id,
        )

        return {
            'where': where_clause,
        }
