"""
backend.apps.organisation.stores.updated_organisation
"""

from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.geo.stores.protocols import (
    SavedPlaceProtocol,
    SavedFinancePlaceProtocol,
)
from backend.apps.organisation.extractors.protocols import (
    ExtractedOrganisationFieldsProtocol,
)
from backend.apps.organisation.models import OrganisationModel
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.organisation.types import OrganisationTypes
from backend.apps.role.role_type import RoleType
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedOrganisation(Flowable, SQLReadingMixin):
    """
    SavedFinancePlaceProtocol |
    SavedPlaceProtocol |
    DBConnectedProtocol |
    ExtractedOrganisationFieldsProtocol -> (
        UpdatedOrganisation
    ) -> OrganisationProtocol
    """

    SQL_FILE_PATH: str = 'apps/organisation/queries/updated_organisation.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_organisation_fields: ExtractedOrganisationFieldsProtocol
    _saved_place: SavedPlaceProtocol
    _saved_finance_place: SavedFinancePlaceProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return super().is_active() and (
            self._saved_place.place_geo is not None
        )

    async def output(self) -> OrganisationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()

        sql_values = self._prepare_sql_values()
        fields_data = sql_values.pop('fields_data')

        try:
            organisation = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': sql_values.get('account_id'),
                    'organisation_id': sql_values.get('organisation_id'),
                    'fields': fields_data,
                },
            ) from exc
        else:
            return OrganisationProtocol(
                organisation=OrganisationModel(**organisation)
                if organisation
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account = self._request.get('account')
        account_id = funcs.cast(account.account_id, 'int')
        organisation_id = funcs.cast(account.organisation_id, 'int')
        organisation_type = (
            OrganisationTypes.PUBLIC.value
            if self._kwargs.get('is_public')
            else OrganisationTypes.PRIVATE.value
        )
        fields_data = {
            'organisation_type': funcs.cast(
                organisation_type, 'organisationtypes'
            ),
            'organisation_name': funcs.cast(
                self._extracted_organisation_fields.organisation_fields.get(
                    'organisation_name'
                ),
                'varchar',
            ),
            'coc': funcs.cast(
                self._extracted_organisation_fields.organisation_fields.get(
                    'coc'
                ),
                'varchar',
            ),
            'vat_rate': funcs.cast(
                self._extracted_organisation_fields.organisation_fields.get(
                    'vat_rate'
                ),
                'int',
            ),
            'vat_number': funcs.cast(
                self._extracted_organisation_fields.organisation_fields.get(
                    'vat_number'
                ),
                'varchar',
            ),
            'is_finance_coc_geo': funcs.cast(
                self._extracted_organisation_fields.organisation_fields.get(
                    'is_finance_coc_geo'
                ),
                'boolean',
            ),
            'finance_email': funcs.cast(
                self._extracted_organisation_fields.organisation_fields.get(
                    'finance_email'
                ),
                'varchar',
            ),
            'coc_geo_id': funcs.cast(
                self._saved_place.place_geo.geo_id, 'int'
            ),
            'service_fee': funcs.cast(
                None, 'int'
            ),  # do not overwrite initial service fee
            'finance_geo_id': funcs.cast(
                self._saved_finance_place.finance_place_geo.geo_id
                if self._saved_finance_place.finance_place_geo is not None
                else None,
                'int',
            ),
        }
        values = Values(**fields_data)

        return {
            'account_id': account_id,
            'fields_data': fields_data,
            'organisation_id': organisation_id,
            'values': values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if self._kwargs.get('is_public') is None:
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text='Organisation type is missing in the UpdatedOrganisation component',
            )

        account = self._request.get('account')
        role = account.role_type
        if role != RoleType.OWNER.value:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='role_type.not_valid',
                error_text='Only users with role `OWNER` can change organisation details',
            )
