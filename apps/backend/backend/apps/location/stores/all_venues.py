"""
backend.apps.location.stores.all_venues
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.base.extractors.protocols import ExtractedPaginationProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedSeoEntitySlugProtocol,
)
from backend.apps.location.stores.protocols import SeoCityVenuesProtocol
from backend.apps.venue.models import VenueModel
from backend.apps.venue_tag.extractors.protocols import (
    ExtractedVenueTagProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class AllSeoCityVenues(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSeoEntitySlugProtocol |
    ExtractedVenueTagProtocol |
    ExtractedPaginationProtocol -> (
        AllSeoCityVenues
    ) -> SeoCityVenuesProtocol
    """

    SQL_FILE_PATH: str = 'apps/location/queries/all_city_venues.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_pagination: ExtractedPaginationProtocol
    _extracted_seo_entity_slug: ExtractedSeoEntitySlugProtocol
    _extracted_venue_tag: ExtractedVenueTagProtocol

    async def output(self) -> SeoCityVenuesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_seo_entity_slug.city_slug:
            return SeoCityVenuesProtocol(
                result=[],
                page=self._extracted_pagination.pagination.page,
                size=self._extracted_pagination.pagination.size,
                total_pages=1,
            )

        sql_values = self._prepare_sql_values()

        try:
            result = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'slug': self._extracted_seo_entity_slug.slug,
                },
            ) from exc
        else:
            seo_entity_venues = [
                VenueModel(**venue) for venue in result.get('result')
            ]
            total_pages = result.get('total_pages') or 1

            return SeoCityVenuesProtocol(
                result=seo_entity_venues,
                page=self._extracted_pagination.pagination.page,
                size=self._extracted_pagination.pagination.size,
                total_pages=total_pages,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        page = funcs.cast(self._extracted_pagination.pagination.page, 'int')
        size = funcs.cast(self._extracted_pagination.pagination.size, 'int')
        slug = funcs.cast(self._extracted_seo_entity_slug.slug, 'varchar')
        tag = funcs.cast(self._extracted_venue_tag.venue_tag, 'varchar')

        return {
            'page': page,
            'size': size,
            'slug': slug,
            'tag': tag,
        }
