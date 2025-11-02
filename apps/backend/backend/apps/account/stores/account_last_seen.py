"""
backend.apps.account.stores.account_last_seen
"""

from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AccountLastSeen(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    AccountProtocol -> (
        AccountLastSeen
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/update_account.sql'

    # Inputs
    _account: AccountProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._account.account:
            return AccountProtocol(account=self._account.account)

        sql_values = self._prepare_sql_values()

        try:
            await self.run_query('execute_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'account_id': self._account.account.account_id},
            ) from exc
        else:
            return AccountProtocol(
                account=self._account.account
            )  # account with tokens

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._account.account.account_id, 'int')
        values = Values(
            first_name=funcs.cast(None, 'varchar'),
            last_name=funcs.cast(None, 'varchar'),
            locale=funcs.cast(None, 'varchar'),
            email_verified=funcs.cast(None, 'boolean'),
            is_pending_update=funcs.cast(None, 'boolean'),
            phone_verified=funcs.cast(None, 'boolean'),
            account_state=funcs.cast(None, 'accountstates'),
            is_subscribed=funcs.cast(None, 'boolean'),
            last_seen=funcs.cast(True, 'boolean'),
            trigger_updated_at=funcs.cast(None, 'boolean'),
        )

        return {
            'account_id': account_id,
            'values': values,
        }
