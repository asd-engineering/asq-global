"""
backend.apps.venue.resources.deleted_venue
"""
from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.role.role_type import RoleType
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue.models import VenueModel
from backend.apps.venue.stores.protocols import (
    VenueProtocol,
)
from backend.apps.venue.validators.protocols import AllowedDeletedVenueProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class DeletedVenue(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol |
    AllowedDeletedVenueProtocol -> ( DeletedVenue ) -> VenueProtocol
    """

    SQL_FILE_PATH: str = 'apps/venue/queries/deleted_venue.sql'

    # Inputs
    _allowed_deleted_venue: AllowedDeletedVenueProtocol
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> VenueProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            deleted_venue = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'venue_id': self._extracted_venue_id.venue_id},
            ) from exc
        else:
            if not deleted_venue:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'venue_id': self._extracted_venue_id.venue_id},
                )

            return VenueProtocol(
                venue=VenueModel(**deleted_venue) if deleted_venue else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

        return {
            'venue_id': venue_id,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        role_type = account.role_type
        if not role_type:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='Current user is not a vendor',
                error_meta={'account': account.model_dump()},
            )
        organisation_id = account.organisation_id
        if not organisation_id:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='The vendor has no organisation created',
                error_meta={'account': account.model_dump()},
            )

        is_deletion_allowed = self._allowed_deleted_venue.is_allowed
        if not is_deletion_allowed:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='venue.not_deletable',
                error_text='Venue is not deletable',
                error_meta={'venue_id': self._extracted_venue_id.venue_id},
            )

        if role_type != RoleType.OWNER.value:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='role_type.not_valid',
                error_text='Only the user with role `OWNER` can delete the venue',
                error_meta={'account': account.model_dump()},
            )
