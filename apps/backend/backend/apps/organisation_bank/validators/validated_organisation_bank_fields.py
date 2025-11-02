"""
backend.apps.organisation_bank.validators.validated_organisation_bank_fields
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.organisation_bank.extractors.protocols import (
    ExtractedOrganisationBankFieldsProtocol,
)
from backend.apps.organisation_bank.validators.protocols import (
    ValidatedOrganisationBankFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ValidatedOrganisationBankFields(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedOrganisationBankFieldsProtocol -> (
        ValidatedOrganisationBankFields
    ) -> ValidatedOrganisationBankFieldsProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/organisation_bank/queries/validate_organisation_bank_fields.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_organisation_bank_fields: ExtractedOrganisationBankFieldsProtocol

    async def output(self) -> ValidatedOrganisationBankFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account: AccountModel = self._request.get('account')

        try:
            # sql_values = self._prepare_sql_values()
            # is_valid = await self.run_query('fetchval_b', **sql_values)
            # ToDo: Improve validation logic after production
            # -- disabled code to prevent any further issues with IBAN
            is_valid = True
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'account_id': account.account_id},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not is_valid:
                raise exceptions.RequestDataError(
                    error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                    entity=self.__class__.__name__,
                    error_key='bank_ascription.not_valid',
                    error_text='Bank ascription is not valid',
                    error_meta={
                        'bank_ascription': self._extracted_organisation_bank_fields.bank_ascription
                    },
                )

            return ValidatedOrganisationBankFieldsProtocol(
                bank_ascription=self._extracted_organisation_bank_fields.bank_ascription,
                iban=self._extracted_organisation_bank_fields.iban,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        account_id = funcs.cast(account.account_id, 'int')
        bank_ascription = funcs.cast(
            self._extracted_organisation_bank_fields.bank_ascription, 'varchar'
        )

        return {
            'account_id': account_id,
            'bank_ascription': bank_ascription,
        }
