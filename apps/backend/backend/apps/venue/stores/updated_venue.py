"""
backend.apps.venue.stores.updated_venue
"""

from typing import Any, Dict

from buildpg import Values, funcs, MultipleValues

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.geo.stores.protocols import SavedPlaceProtocol
from backend.apps.role.role_type import RoleType
from backend.apps.venue.extractors.protocols import (
    ExtractedVenueUpdatingFieldsProtocol,
    ExtractedVenueIdProtocol,
)
from backend.apps.venue.models import VenueModel
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedVenue(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol |
    ExtractedVenueUpdatingFieldsProtocol |
    SavedPlaceProtocol -> ( UpdatedVenue ) -> VenueProtocol
    """

    SQL_FILE_PATH: str = 'apps/venue/queries/updated_venue.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol
    _saved_place: SavedPlaceProtocol
    _venue_fields: ExtractedVenueUpdatingFieldsProtocol

    async def output(self) -> VenueProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            venue = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'venue_id': self._extracted_venue_id.venue_id,
                    'fields': self._venue_fields.venue_fields,
                },
            ) from exc
        else:
            if venue is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'venue_id': self._extracted_venue_id.venue_id},
                )
            return VenueProtocol(venue=VenueModel(**venue))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        fields = self._venue_fields.venue_fields
        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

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
            'is_active': funcs.cast(fields.is_active, 'boolean'),
            'venue_type': funcs.cast(fields.venue_type, 'venuetype'),
        }
        values = Values(**fields_data)

        working_time = [
            Values(
                week_day=funcs.cast(working_time.week_day, 'int'),
                open_time=funcs.cast(working_time.open_time, 'int'),
                close_time=funcs.cast(working_time.close_time, 'int'),
            )
            for working_time in fields.working_time or {}
        ]

        try:
            working_time_values = MultipleValues(*working_time)
        except IndexError:
            working_time = [
                Values(
                    week_day=funcs.cast(None, 'int'),
                    open_time=funcs.cast(None, 'int'),
                    close_time=funcs.cast(None, 'int'),
                )
            ]
            working_time_values = MultipleValues(*working_time)

        return {
            'values': values,
            'venue_id': venue_id,
            'working_time_values': working_time_values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        fields = self._venue_fields.venue_fields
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

        if fields.is_active and role_type != RoleType.OWNER.value:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='role_type.not_valid',
                error_text='Only users with role `OWNER` can activate the venue',
            )
