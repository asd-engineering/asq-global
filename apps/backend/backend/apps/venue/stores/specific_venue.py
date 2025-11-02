"""
backend.apps.venue.resources.specific_venue
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
from backend.apps.slug.validators.protocols import SlugLevelsProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue.models import VenueModel
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _SpecificVenue(Flowable, SQLReadingMixin):
    """
    ExtractedVenueIdProtocol |
    DBConnectedProtocol -> ( _SpecificVenue ) -> VenueProtocol
    """

    SQL_FILE_PATH: str = 'apps/venue/queries/specific_venue.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return super().is_active() and self._is_ready()

    async def output(self) -> VenueProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        identifier = sql_values.pop('identifier', None)

        try:
            venue = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_meta={
                    'identifier': identifier,
                },
                error_text=str(exc),
            ) from exc
        else:
            if venue is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'identifier': identifier,
                    },
                )
        return VenueProtocol(venue=VenueModel(**venue))

    def _prepare_sql_values(self):
        """
        Generate where clause for each of the class members
        """

        raise NotImplementedError()

    def _is_ready(self):
        """
        Generate where clause for each of the class members
        """

        raise NotImplementedError()


class SpecificVenueById(_SpecificVenue):
    """
    ExtractedVenueIdProtocol |
    DBConnectedProtocol -> ( SpecificVenueById ) -> VenueProtocol
    """

    # Inputs
    _extracted_venue_id: ExtractedVenueIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = funcs.AND(
            V('v.venue_id')
            == funcs.cast(self._extracted_venue_id.venue_id, 'int'),
            V('v.is_deleted').is_(V('false')),
        )

        return {
            'identifier': self._extracted_venue_id.venue_id,
            'where': where_clause,
        }

    def _is_ready(self):
        """
        Check readiness of the inputs
        """

        return (
            hasattr(self, '_extracted_venue_id')
            and self._extracted_venue_id.venue_id
        )


class SpecificVenueBySlug(_SpecificVenue):
    """
    SlugLevelsProtocol |
    DBConnectedProtocol -> ( SpecificVenueBySlug ) -> VenueProtocol
    """

    # Inputs
    _slug_levels: SlugLevelsProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        venue_hash = self._slug_levels.slug.venue_hash
        venue_slug = self._slug_levels.slug.venue_slug
        venue_url = f'/{venue_hash}/{venue_slug}'
        where_clause = V('v.venue_url') == funcs.cast(venue_url, 'varchar')

        return {
            'identifier': venue_url,
            'where': where_clause,
        }

    def _is_ready(self):
        """
        Check readiness of the inputs
        """

        return (
            hasattr(self, '_slug_levels') and self._slug_levels.slug.venue_hash
        )
