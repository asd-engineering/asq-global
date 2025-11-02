"""
backend.apps.event.stores.deleted_notification
"""

from typing import Any, Dict

from buildpg import SqlBlock, funcs, V

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.event.extractors.protocols import (
    ExtractedEventNotificationIdProtocol,
)
from backend.apps.event.models import EventNotification
from backend.apps.event.stores.protocols import EventNotificationProtocol
from backend.apps.event.utils import get_all_vendor_accounts_query
from backend.reflow import Flowable
from backend.utils import exceptions


class DeletedNotification(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedEventNotificationIdProtocol -> (
        DeletedNotification
    ) -> EventNotificationProtocol
    """

    SQL_FILE_PATH: str = 'apps/event/queries/delete_notification.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_event_notification_id: ExtractedEventNotificationIdProtocol

    async def output(self) -> EventNotificationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            notification = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return EventNotificationProtocol(
                event_notification=EventNotification(**notification)
                if notification
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        account_id = account.account_id
        organisation_id = account.organisation_id

        event_notification_id = (
            self._extracted_event_notification_id.event_notification_id
        )

        if organisation_id:
            _sub_query = get_all_vendor_accounts_query(organisation_id)
            where_clause = funcs.AND(
                SqlBlock(V('en.account_id').in_(_sub_query)),
                V('en.event_notification_id')
                == funcs.cast(event_notification_id, 'int'),
                funcs.NOT(V('en.is_deleted')),
            )
        else:
            where_clause = funcs.AND(
                V('en.event_notification_id')
                == funcs.cast(event_notification_id, 'int'),
                V('en.account_id') == funcs.cast(account_id, 'int'),
                funcs.NOT(V('en.is_deleted')),
            )

        return {
            'where': where_clause,
        }
