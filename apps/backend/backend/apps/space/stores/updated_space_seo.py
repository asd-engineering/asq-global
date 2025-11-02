"""
backend.apps.space.stores.updated_space_seo
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceSeoProtocol
from backend.apps.space.models import SpaceSeoModel
from backend.apps.space.stores.protocols import SpaceSeoProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedSpaceSeo(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceSeoProtocol |
    ExtractedLocaleProtocol -> (
        UpdatedSpaceSeo
    ) -> SpaceSeoProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/updated_space_seo.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_seo: ExtractedSpaceSeoProtocol
    _extracted_locale: ExtractedLocaleProtocol

    async def output(self) -> SpaceSeoProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space_seo = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'details': self._extracted_space_seo.seo.model_dump()
                },
            ) from exc
        else:
            return SpaceSeoProtocol(seo=SpaceSeoModel(**space_seo))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(self._extracted_locale.locale.lower(), 'varchar')
        space_id = funcs.cast(self._extracted_space_seo.seo.space_id, 'int')
        h1 = funcs.cast(
            self._extracted_space_seo.seo.h1,
            'varchar',
        )
        h2 = funcs.cast(
            self._extracted_space_seo.seo.h2,
            'varchar',
        )
        description = funcs.cast(
            self._extracted_space_seo.seo.description,
            'text',
        )

        return {
            'locale': locale,
            'space_id': space_id,
            'h1': h1,
            'h2': h2,
            'description': description,
        }
