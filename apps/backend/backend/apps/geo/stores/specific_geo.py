"""
backend.apps.geo.stores.specific_geo_by_id
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
from backend.apps.geo.extractors.protocols import (
    ExtractedGeoIdProtocol,
    ExtractedPlacesIdsProtocol,
)
from backend.apps.geo.models import GeoModel
from backend.apps.geo.stores.protocols import GeoProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _SpecificGeo(Flowable, SQLReadingMixin):
    """
    ExtractedGeoIdProtocol |
    DBConnectedProtocol |
    ExtractedPlacesIdsProtocol -> ( _SpecificGeo ) -> GeoProtocol
    """

    SQL_FILE_PATH: str = 'apps/geo/queries/specific_geo.sql'

    COLUMN: str

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_geo_id: ExtractedGeoIdProtocol
    _extracted_places_ids: ExtractedPlacesIdsProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return hasattr(self, '_db_connected') and (
            hasattr(self, '_extracted_geo_id')
            or hasattr(self, '_extracted_places_ids')
        )

    async def output(self) -> GeoProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            geo = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if geo is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                )
            return GeoProtocol(geo=GeoModel(**geo))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class SpecificGeoById(_SpecificGeo):
    """
    ExtractedGeoIdProtocol |
    DBConnectedProtocol -> ( SpecificGeoById ) -> GeoProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        col = V('g.geo_id')
        col_value = funcs.cast(self._extracted_geo_id.geo_id, 'int')

        return {
            'col': col,
            'col_value': col_value,
        }


class SpecificGeoByPlaceId(_SpecificGeo):
    """
    ExtractedPlacesIdsProtocol |
    DBConnectedProtocol -> ( SpecificGeoByPlaceId ) -> GeoProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        col = V('g.place_id')
        col_value = funcs.cast(
            self._extracted_places_ids.place_id
            or self._extracted_places_ids.finance_place_id,
            'varchar',
        )

        return {
            'col': col,
            'col_value': col_value,
        }
