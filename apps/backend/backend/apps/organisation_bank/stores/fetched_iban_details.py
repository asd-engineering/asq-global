"""
backend.apps.organisation_bank.stores.fetched_iban_details
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.organisation_bank.models import OrganisationBank
from backend.apps.organisation_bank.stores.protocols import (
    SpecificOrganisationBankDataProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class FetchedIbanDetails(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        FetchedIbanDetails
    ) -> SpecificOrganisationBankDataProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/organisation_bank/queries/fetch_iban_details.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> SpecificOrganisationBankDataProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            record = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpecificOrganisationBankDataProtocol(
                organisation_bank_info=OrganisationBank(**record)
                if record
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        organisation_id = funcs.cast(account.organisation_id, 'int')

        return {
            'organisation_id': organisation_id,
        }
