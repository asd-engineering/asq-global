"""
backend.apps.rel_account_event.stores.all_user_system_notifications
"""

from typing import Any, Dict, Optional

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.rel_account_event.models import UserEventModel
from backend.apps.rel_account_event.stores.protocols import UserEventsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllUserSystemNotifications(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        AllUserSystemNotifications
    ) -> UserEventsProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/rel_account_event/queries/all_user_system_notifications.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> UserEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        account_id = sql_values.get('account_id')

        if not account_id:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='No request account available',
            )

        try:
            events = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return UserEventsProtocol(
                events=[UserEventModel(**event) for event in events]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: Optional[AccountModel] = (
            self._request.get('account') if self._request else None
        )
        account_id = funcs.cast(account.account_id, 'int') if account else None

        return {
            'account_id': account_id,
        }
