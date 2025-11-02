"""
backend.apps.location.stores.all_seo_entities
"""

from typing import Any, Dict

from buildpg import funcs, V

from backend.apps.base.extractors.protocols import (
    ExtractedPaginationProtocol,
    ExtractedLocaleProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.geo.extractors.protocols import ExtractedLocationProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedSeoEntityTypeProtocol,
    ExtractedSeoEntitySlugProtocol,
)
from backend.apps.location.models import LocationModel
from backend.apps.location.stores.protocols import SeoEntitiesProtocol
from backend.apps.location.types import LocationType
from backend.reflow import Flowable
from backend.utils import exceptions


class AllSeoEntities(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedLocaleProtocol |
    ExtractedSeoEntityTypeProtocol |
    ExtractedPaginationProtocol |
    ExtractedLocationProtocol -> (
        AllSeoEntities
    ) -> SeoEntitiesProtocol
    """

    SQL_FILE_PATH: str = ''

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_location: ExtractedLocationProtocol
    _extracted_pagination: ExtractedPaginationProtocol
    _extracted_seo_entity_type: ExtractedSeoEntityTypeProtocol

    async def output(self) -> SeoEntitiesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            result = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            seo_entities = result.get('result') or []
            total_pages = result.get('total_pages') or 1

            return SeoEntitiesProtocol(
                result=[LocationModel(**entity) for entity in seo_entities],
                page=self._extracted_pagination.pagination.page,
                size=4
                if self._extracted_location.location
                else self._extracted_pagination.pagination.size,
                total_pages=total_pages,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = {}

        locale = funcs.cast(self._extracted_locale.locale.lower(), 'varchar')
        page = funcs.cast(self._extracted_pagination.pagination.page, 'int')
        size = funcs.cast(self._extracted_pagination.pagination.size, 'int')

        if self._extracted_location.location is not None:
            values['has_location_filter'] = funcs.cast(True, 'boolean')
            values['longitude'] = funcs.cast(
                self._extracted_location.location.longitude, 'float4'
            )
            values['latitude'] = funcs.cast(
                self._extracted_location.location.latitude, 'float4'
            )
            size = funcs.cast(4, 'int')

        if (
            self._extracted_seo_entity_type.seo_entity_type
            == LocationType.REGION
        ):
            self.SQL_FILE_PATH = 'apps/location/queries/all_regions.sql'
            where_clause = (
                V('true')
                if self._extracted_seo_entity_type.show_all
                else V('sr.counter') > 0
            )
            values['where'] = where_clause
        else:
            values['has_location_filter'] = funcs.cast(False, 'boolean')
            values['longitude'] = funcs.cast(None, 'float4')
            values['latitude'] = funcs.cast(None, 'float4')
            self.SQL_FILE_PATH = 'apps/location/queries/all_cities.sql'
            where_clause = (
                V('true')
                if self._extracted_seo_entity_type.show_all
                else V('sc.counter') > 0
            )
            values['where'] = where_clause

        values['locale'] = locale
        values['page'] = page
        values['size'] = size

        return values


class AllSeoRegionCities(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedLocaleProtocol |
    ExtractedPaginationProtocol |
    ExtractedSeoEntitySlugProtocol -> (
        AllSeoEntities
    ) -> SeoEntitiesProtocol
    """

    SQL_FILE_PATH: str = 'apps/location/queries/all_cities_by_region.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_pagination: ExtractedPaginationProtocol
    _extracted_seo_entity_slug: ExtractedSeoEntitySlugProtocol

    async def output(self) -> SeoEntitiesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            result = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'slug': self._extracted_seo_entity_slug.slug},
            ) from exc
        else:
            seo_entities = result.get('result') or []
            total_pages = result.get('total_pages') or 1

            return SeoEntitiesProtocol(
                result=[LocationModel(**entity) for entity in seo_entities],
                page=self._extracted_pagination.pagination.page,
                size=self._extracted_pagination.pagination.size,
                total_pages=total_pages,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(self._extracted_locale.locale.lower(), 'varchar')
        page = funcs.cast(self._extracted_pagination.pagination.page, 'int')
        size = funcs.cast(self._extracted_pagination.pagination.size, 'int')

        where_clause = V(
            'false'
        )  # if city slug is provided return empty array

        if not self._extracted_seo_entity_slug.city_slug:
            where_clause = funcs.AND(
                V('sc.counter') > 0,
                V('sr.seo_region_slug')
                == self._extracted_seo_entity_slug.slug,
            )

        return {
            'locale': locale,
            'page': page,
            'size': size,
            'where': where_clause,
        }
