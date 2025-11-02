"""
backend.apps.organisation_reliability_rating.stores.specific_organisation_rating
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.organisation_reliability_rating.models import (
    OrganisationRatingModel,
)
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _SpecificOrganisationRating(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( _SpecificOrganisationRating ) -> OrganisationRatingProtocol
    """

    SQL_FILE_PATH: str = 'apps/organisation_reliability_rating/queries/specific_organisation_reliability_rating.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> OrganisationRatingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            rating = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return OrganisationRatingProtocol(
                rating=OrganisationRatingModel(**rating) if rating else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """
        raise NotImplementedError()

    def _is_ready(self) -> bool:
        """
        Check readiness of the inputs
        """
        raise NotImplementedError()


class SpecificOrganisationRatingBySpaceId(_SpecificOrganisationRating):
    """
    ExtractedSpaceIdProtocol |
    DBConnectedProtocol -> ( SpecificOrganisationRatingBySpaceId ) -> OrganisationRatingProtocol
    """

    # Inputs
    _extracted_space_id: ExtractedSpaceIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('s.space_id') == funcs.cast(
            self._extracted_space_id.space_id, 'int'
        )

        return {
            'where': where_clause,
        }

    def _is_ready(self) -> bool:
        """
        Check readiness of the inputs
        """

        return hasattr(self, '_extracted_space_id') and bool(
            self._extracted_space_id.space_id
        )


class SpecificOrganisationRatingByVenueId(_SpecificOrganisationRating):
    """
    ExtractedSpaceIdProtocol |
    DBConnectedProtocol -> ( SpecificOrganisationRatingByVenueId ) -> OrganisationRatingProtocol
    """

    # Inputs
    _extracted_venue_id: ExtractedVenueIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('v.venue_id') == funcs.cast(
            self._extracted_venue_id.venue_id, 'int'
        )

        return {
            'where': where_clause,
        }

    def _is_ready(self) -> bool:
        """
        Check readiness of the inputs
        """

        return hasattr(self, '_extracted_venue_id') and bool(
            self._extracted_venue_id.venue_id
        )
