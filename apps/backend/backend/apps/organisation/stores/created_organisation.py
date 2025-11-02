"""
backend.apps.organisation.stores.created_organisation
"""

from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account_organisation.validators.protocols import (
    UniqueOwnershipProtocol,
)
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
from backend.apps.organisation.validators.protocols import (
    ValidOrganisationProtocol,
)
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedOrganisation(Flowable, SQLReadingMixin):
    """
    SavedFinancePlaceProtocol |
    SavedPlaceProtocol |
    DBConnectedProtocol |
    ExtractedOrganisationFieldsProtocol |
    UniqueOwnershipProtocol |
    ValidOrganisationProtocol |
    ExtractedAccountIdProtocol -> (
        CreatedOrganisation
    ) -> OrganisationProtocol
    """

    SQL_FILE_PATH: str = 'apps/organisation/queries/created_organisation.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol
    _extracted_organisation_fields: ExtractedOrganisationFieldsProtocol
    _saved_place: SavedPlaceProtocol
    _saved_finance_place: SavedFinancePlaceProtocol
    _unique_ownership: UniqueOwnershipProtocol
    _valid_organisation: ValidOrganisationProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """
        return (
            super().is_active()
            and self._unique_ownership.is_allowed
            and self._valid_organisation.is_valid
            and (self._saved_place.place_geo is not None)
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
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': fields_data,
                    'account_id': self._extracted_account_id.account_id,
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

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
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
            'service_fee': funcs.cast(
                settings.DEFAULT_SERVICE_FEE_RATE, 'int'
            ),
            'coc_geo_id': funcs.cast(
                self._saved_place.place_geo.geo_id, 'int'
            ),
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
            'values': values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if self._kwargs.get('is_public') is None:
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity='organisation',
                error_text='Organisation type is missing in the CreatedOrganisation component',
            )
