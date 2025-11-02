"""
backend.apps.venue.resources.created_venue
"""

from typing import Any, Dict

from buildpg import Values, funcs, MultipleValues

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.geo.stores.protocols import SavedPlaceProtocol
from backend.apps.venue.extractors.protocols import (
    ExtractedVenueCreationFieldsProtocol,
)
from backend.apps.venue.models import VenueModel
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedVenue(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueCreationFieldsProtocol |
    SavedPlaceProtocol -> ( CreatedVenue ) -> VenueProtocol
    """

    SQL_FILE_PATH: str = 'apps/venue/queries/created_venue.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _saved_place: SavedPlaceProtocol
    _venue_fields: ExtractedVenueCreationFieldsProtocol

    async def output(self) -> VenueProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            venue = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._venue_fields.venue_fields.model_dump()
                },
            ) from exc
        else:
            return VenueProtocol(venue=VenueModel(**venue) if venue else None)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        fields = self._venue_fields.venue_fields
        account_id = funcs.cast(account.account_id, 'int')
        organisation_id = funcs.cast(account.organisation_id, 'int')

        geo_id = (
            self._saved_place.place_geo.geo_id
            if self._saved_place.place_geo is not None
            else None
        )

        fields_data = {
            'venue_name': funcs.cast(fields.venue_name, 'varchar'),
            'venue_description': funcs.cast(
                fields.venue_description, 'varchar'
            ),
            'venue_rules': funcs.cast(fields.venue_rules, 'varchar'),
            'geo_id': funcs.cast(geo_id, 'int'),
            'allow_customer_catering': funcs.cast(
                fields.allow_customer_catering, 'boolean'
            ),
            'contact_name': funcs.cast(fields.contact_name, 'varchar'),
            'contact_phone': funcs.cast(fields.contact_phone, 'varchar'),
            'contact_email': funcs.cast(fields.contact_email, 'varchar'),
            'venue_type': funcs.cast(fields.venue_type, 'venuetype'),
        }
        values = Values(**fields_data)

        try:
            working_time = [
                Values(
                    week_day=funcs.cast(working_time.week_day, 'int'),
                    open_time=funcs.cast(working_time.open_time, 'int'),
                    close_time=funcs.cast(working_time.close_time, 'int'),
                )
                for working_time in self._venue_fields.venue_fields.working_time
                or {}
            ]

            working_time_values = MultipleValues(*working_time)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'fields': fields.model_dump()},
            ) from exc

        return {
            'account_id': account_id,
            'organisation_id': organisation_id,
            'values': values,
            'working_time_values': working_time_values,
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
