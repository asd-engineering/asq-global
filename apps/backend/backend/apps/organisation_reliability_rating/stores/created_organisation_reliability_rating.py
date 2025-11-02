"""
backend.apps.organisation_reliability_rating.stores.created_organisation_reliability_rating
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.organisation_reliability_rating.models import (
    OrganisationRatingModel,
)
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedOrganisationReliabilityRating(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    OrganisationProtocol -> (
        CreatedOrganisationReliabilityRating
    ) -> OrganisationRatingProtocol
    """

    SQL_FILE_PATH: str = 'apps/organisation_reliability_rating/queries/created_organisation_reliability_rating.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _organisation: OrganisationProtocol

    async def output(self) -> OrganisationRatingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            rating = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'organisation_id': self._organisation.organisation.organisation_id
                },
            ) from exc
        else:
            return OrganisationRatingProtocol(
                rating=OrganisationRatingModel(**rating) if rating else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        organisation_id = funcs.cast(
            self._organisation.organisation.organisation_id, 'int'
        )

        return {
            'organisation_id': organisation_id,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._organisation.organisation:
            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text='Organisation is missing in the CreatedOrganisationReliabilityRating component',
            )
