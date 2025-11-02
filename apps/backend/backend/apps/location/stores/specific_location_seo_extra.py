"""
backend.apps.location.stores.specific_location_seo_extra
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedLocationIdProtocol,
)
from backend.apps.location.models import CitySEOExtraModel
from backend.apps.location.stores.protocols import LocationSeoExtraProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificLocationSeoExtra(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedLocationIdProtocol |
    ExtractedLocaleProtocol -> (
        SpecificLocationSeoExtra
    ) -> LocationSeoExtraProtocol
    """

    SQL_FILE_PATH: str = 'apps/location/queries/all_city_extra_seo.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_location_id: ExtractedLocationIdProtocol

    async def output(self) -> LocationSeoExtraProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            location_seo_extra = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'location_id': self._extracted_location_id.location_id,
                    'locale': self._extracted_locale.locale.value,
                },
            ) from exc
        else:
            return LocationSeoExtraProtocol(
                seo_extra=[
                    CitySEOExtraModel(**seo_extra)
                    for seo_extra in location_seo_extra
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(self._extracted_locale.locale.lower(), 'varchar')
        location_id = funcs.cast(
            self._extracted_location_id.location_id, 'int'
        )
        where_clause = funcs.AND(
            V('cse.language') == locale,
            V('cse.city_id') == location_id,
        )

        return {
            'where': where_clause,
        }
