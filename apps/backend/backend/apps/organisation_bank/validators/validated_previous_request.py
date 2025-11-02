"""
backend.apps.organisation_bank.validators.validated_previous_request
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
    ValidatedPreviousRequestProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ValidatedPreviousRequest(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedOrganisationBankFieldsProtocol -> (
        ValidatedPreviousRequest
    ) -> ValidatedPreviousRequestProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/organisation_bank/queries/validate_previous_bluem_request.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_organisation_bank_fields: ExtractedOrganisationBankFieldsProtocol

    async def output(self) -> ValidatedPreviousRequestProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account: AccountModel = self._request.get('account')
        sql_values = self._prepare_sql_values()

        try:
            is_exist = await self.run_query('fetchval_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'organisation_id': account.organisation_id},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if is_exist:
                raise exceptions.RequestDataError(
                    error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                    entity=self.__class__.__name__,
                    error_key='bank_ascription.already_validated',
                    error_text='Bank ascription is already validated',
                    error_meta={
                        'bank_ascription': self._extracted_organisation_bank_fields.bank_ascription
                    },
                )
            return ValidatedPreviousRequestProtocol(
                is_exist=True,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        organisation_id = funcs.cast(account.organisation_id, 'int')
        bank_ascription = funcs.cast(
            self._extracted_organisation_bank_fields.bank_ascription,
            'text',
        )

        return {
            'bank_ascription': bank_ascription,
            'organisation_id': organisation_id,
        }
