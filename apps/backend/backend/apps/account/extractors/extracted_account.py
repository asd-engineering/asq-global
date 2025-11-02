"""
backend.apps.account.extractors.extracted_account
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedNotificationDetailsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedNotificationAccount(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedNotificationDetailsProtocol -> ( ExtractedNotificationAccount ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/specific_account.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_notification_details: ExtractedNotificationDetailsProtocol

    # State
    _raise_error: bool

    def __init__(self, raise_error: bool = True):
        """
        Producing strongly typed output for other step-components
        """

        super().__init__()
        self._raise_error = raise_error

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        if not sql_values['where']:
            return AccountProtocol(account=None)

        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            if self._raise_error:
                raise exceptions.RecordReadingError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
            else:
                account = None

        return AccountProtocol(account=dict(account) if account else account)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        # get the account ID from the notification callback URL
        callback_url = (
            self._extracted_notification_details.notification_details.channel.callback_url
        )  # https://asq.global/api/calendar/notification/2140/

        try:
            account_id = int(callback_url.split('/')[-2])  # 2140
        except (IndexError, ValueError):
            where_clause = None
        else:
            where_clause = V('a.account_id') == funcs.cast(account_id, 'int')

        return {
            'where': where_clause,
        }
