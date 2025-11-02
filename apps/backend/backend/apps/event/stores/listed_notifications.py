"""
backend.apps.event.stores.listed_notifications
"""

from typing import Any, Dict

from buildpg import Values, SqlBlock, V, funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.event.extractors.protocols import (
    ExtractedEventNotificationIdsProtocol,
)
from backend.apps.event.models import EventNotification
from backend.apps.event.stores.protocols import EventNotificationsProtocol
from backend.apps.event.utils import get_all_vendor_accounts_query
from backend.reflow import Flowable
from backend.utils import exceptions


class ListedNotifications(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedEventNotificationIdsProtocol -> (
        ListedNotifications
    ) -> EventNotificationsProtocol
    """

    SQL_FILE_PATH: str = 'apps/event/queries/read_notification.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_event_notification_ids: ExtractedEventNotificationIdsProtocol

    async def output(self) -> EventNotificationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            notifications = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return EventNotificationsProtocol(
                event_notifications=[
                    EventNotification(**event) for event in notifications
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        account_id = account.account_id

        notification_ids = (
            self._extracted_event_notification_ids.event_notification_ids
        )

        if organisation_id := account.organisation_id:
            _sub_query = get_all_vendor_accounts_query(organisation_id)
            where_clause = funcs.AND(
                SqlBlock(V('en.account_id').in_(_sub_query)),
                V('en.event_notification_id').in_(Values(*notification_ids)),
                funcs.NOT(V('en.is_deleted')),
            )
        else:
            where_clause = funcs.AND(
                V('en.event_notification_id').in_(Values(*notification_ids)),
                V('en.account_id') == funcs.cast(account_id, 'int'),
                funcs.NOT(V('en.is_deleted')),
            )

        return {
            'where': where_clause,
        }
