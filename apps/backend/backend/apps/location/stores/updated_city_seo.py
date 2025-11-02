"""
backend.apps.location.stores.updated_city_seo
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedCitySeoProtocol,
)
from backend.apps.location.models import LocationSeoModel
from backend.apps.location.stores.protocols import LocationSeoProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedCitySeo(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCitySeoProtocol |
    ExtractedLocaleProtocol -> (
        UpdatedCitySeo
    ) -> LocationSeoProtocol
    """

    SQL_FILE_PATH: str = 'apps/location/queries/updated_city_seo.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_city_seo: ExtractedCitySeoProtocol
    _extracted_locale: ExtractedLocaleProtocol

    async def output(self) -> LocationSeoProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            city_seo = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'details': self._extracted_city_seo.seo.model_dump()
                },
            ) from exc
        else:
            return LocationSeoProtocol(seo=LocationSeoModel(**city_seo))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(self._extracted_locale.locale.lower(), 'varchar')
        city_id = funcs.cast(self._extracted_city_seo.seo.city_id, 'int')
        h1 = funcs.cast(
            self._extracted_city_seo.seo.h1,
            'varchar',
        )
        h2 = funcs.cast(
            self._extracted_city_seo.seo.h2,
            'varchar',
        )
        description = funcs.cast(
            self._extracted_city_seo.seo.description,
            'text',
        )

        return {
            'locale': locale,
            'city_id': city_id,
            'h1': h1,
            'h2': h2,
            'description': description,
        }
