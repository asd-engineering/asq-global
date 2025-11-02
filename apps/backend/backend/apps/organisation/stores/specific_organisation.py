"""
backend.apps.organisation.stores.specific_organisation
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.organisation.models import OrganisationModel
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificOrganisation(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        SpecificOrganisation
    ) -> OrganisationProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/organisation/queries/specific_vendor_organisation.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> OrganisationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            organisation = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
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
        account_id = account.account_id
        account_id = funcs.cast(account_id, 'int')

        return {
            'account_id': account_id,
        }
