"""
backend.apps.organisation.validators.valid_organisation
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.organisation.extractors.protocols import (
    ExtractedOrganisationFieldsProtocol,
)
from backend.apps.organisation.validators.protocols import (
    ValidOrganisationProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ValidOrganisation(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedOrganisationFieldsProtocol -> (
        ValidOrganisation
    ) -> ValidOrganisationProtocol
    """

    SQL_FILE_PATH: str = 'apps/organisation/queries/valid_organisation.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_organisation_fields: ExtractedOrganisationFieldsProtocol

    async def output(self) -> ValidOrganisationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            has_duplicates = await self.run_query('fetchval_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'kvk': self._extracted_organisation_fields.organisation_fields.get(
                        'coc'
                    ),
                },
            ) from exc
        else:
            if has_duplicates:
                raise exceptions.RecordCreatingError(
                    entity=self.__class__.__name__,
                    error_text=(
                        'Organisation with KvK number '
                        f'{self._extracted_organisation_fields.organisation_fields.get("coc")} already exists'
                    ),
                    error_key='organisation_exists',
                    error_meta={
                        'kvk': self._extracted_organisation_fields.organisation_fields.get(
                            'coc'
                        ),
                    },
                )

            return ValidOrganisationProtocol(is_valid=not has_duplicates)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        kvk_number = (
            self._extracted_organisation_fields.organisation_fields.get('coc')
        )

        return {
            'kvk_number': funcs.cast(kvk_number, 'varchar'),
        }
