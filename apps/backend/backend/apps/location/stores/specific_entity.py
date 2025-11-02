"""
backend.apps.location.stores.specific_entity
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.geo.extractors.protocols import ExtractedGeoIdProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedSeoEntitySlugProtocol,
)
from backend.apps.location.models import LocationModel
from backend.apps.location.stores.protocols import SeoEntityProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificSeoEntity(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedLocaleProtocol |
    ExtractedSeoEntitySlugProtocol -> (
        SpecificSeoEntity
    ) -> SeoEntityProtocol
    """

    SQL_FILE_PATH: str = 'apps/location/queries/specific_region.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_seo_entity_slug: ExtractedSeoEntitySlugProtocol

    async def output(self) -> SeoEntityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            seo_entity = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'slug': self._extracted_seo_entity_slug.slug,
                    'locale': self._extracted_locale.locale.value,
                },
            ) from exc
        else:
            if not seo_entity:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_text='SEO record not found',
                    error_key='seo.not_found',
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    error_meta={'slug': self._extracted_seo_entity_slug.slug},
                )

            return SeoEntityProtocol(seo_entity=LocationModel(**seo_entity))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(self._extracted_locale.locale.lower(), 'varchar')
        where_clause = V('sr.seo_region_slug') == funcs.cast(
            self._extracted_seo_entity_slug.slug, 'varchar'
        )

        if bool(self._extracted_seo_entity_slug.city_slug):
            self.SQL_FILE_PATH = 'apps/location/queries/specific_city.sql'
            where_clause = V('sc.seo_city_slug') == funcs.cast(
                self._extracted_seo_entity_slug.slug, 'varchar'
            )

        return {
            'locale': locale,
            'where': where_clause,
        }


class SpecificSeoCityByGeoId(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedGeoIdProtocol -> (
        SpecificSeoCityByGeoId
    ) -> SeoEntityProtocol
    """

    SQL_FILE_PATH: str = 'apps/location/queries/specific_city.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_geo_id: ExtractedGeoIdProtocol

    async def output(self) -> SeoEntityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            seo_entity = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'geo_id': self._extracted_geo_id.geo_id},
            ) from exc
        else:
            if not seo_entity:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_text='SEO record not found',
                    error_key='seo.not_found',
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    error_meta={'geo_id': self._extracted_geo_id.geo_id},
                )
            return SeoEntityProtocol(seo_entity=LocationModel(**seo_entity))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(settings.DEFAULT_LOCALE.lower(), 'varchar')
        where_clause = V('g.geo_id') == funcs.cast(
            self._extracted_geo_id.geo_id, 'int'
        )

        return {
            'locale': locale,
            'where': where_clause,
        }


class SpecificSeoRegionByGeoId(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedGeoIdProtocol -> (
        SpecificSeoRegionByGeoId
    ) -> SeoEntityProtocol
    """

    SQL_FILE_PATH: str = 'apps/location/queries/specific_region.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_geo_id: ExtractedGeoIdProtocol

    async def output(self) -> SeoEntityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            seo_entity = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'geo_id': self._extracted_geo_id.geo_id},
            ) from exc
        else:
            if not seo_entity:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_text='SEO record not found',
                    error_key='seo.not_found',
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    error_meta={'geo_id': self._extracted_geo_id.geo_id},
                )
            return SeoEntityProtocol(seo_entity=LocationModel(**seo_entity))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(settings.DEFAULT_LOCALE.lower(), 'varchar')
        where_clause = V('g.geo_id') == funcs.cast(
            self._extracted_geo_id.geo_id, 'int'
        )

        return {
            'locale': locale,
            'where': where_clause,
        }
