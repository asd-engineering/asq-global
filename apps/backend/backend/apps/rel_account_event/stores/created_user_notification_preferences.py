"""
backend.apps.rel_account_event.stores.created_user_notification_preferences
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.rel_account_event.models import UserEventModel
from backend.apps.rel_account_event.stores.protocols import UserEventsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedUserNotificationPreferences(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    AccountProtocol -> (
        CreatedUserNotificationPreferences
    ) -> UserEventsProtocol
    """

    SQL_FILE_PATH: str = 'apps/rel_account_event/queries/create_user_notification_preferences.sql'

    # Inputs
    _account: AccountProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> UserEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        if not self._account.account:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='No request account available',
            )

        if not self._account.account.is_created:
            return UserEventsProtocol(events=[])

        try:
            events = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': self._account.account.account_id,
                },
            ) from exc
        else:
            return UserEventsProtocol(
                events=[UserEventModel(**event) for event in events]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account = self._account.account
        account_id = funcs.cast(account.account_id if account else None, 'int')

        return {
            'account_id': account_id,
        }
