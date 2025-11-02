"""
backend.apps.event.stores.clear_all_notifications
"""

from typing import Any, Dict

from buildpg import V, funcs, SqlBlock

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.event.models import EventNotification
from backend.apps.event.stores.protocols import EventNotificationsProtocol
from backend.apps.event.types import EventTypes
from backend.apps.event.utils import get_all_vendor_accounts_query
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ClearAllNotifications(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol -> (
        ClearAllNotifications
    ) -> EventNotificationsProtocol
    """

    SQL_FILE_PATH: str = 'apps/event/queries/delete_notification.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> EventNotificationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            notifications = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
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
        organisation_id = account.organisation_id
        venue_id = (
            self._extracted_venue_id.venue_id
            if self._extracted_venue_id
            else None
        )

        if venue_id and organisation_id:
            _sub_query = get_all_vendor_accounts_query(organisation_id)
            where_clause = funcs.AND(
                SqlBlock(V('en.account_id').in_(_sub_query)),
                V('en.event_type')
                == funcs.cast(EventTypes.NOTIFICATION.value, 'eventtypes'),
                V('en.venue_id') == funcs.cast(venue_id, 'int'),
                funcs.NOT(V('en.is_deleted')),
            )
        else:
            where_clause = funcs.AND(
                V('en.account_id') == funcs.cast(account_id, 'int'),
                V('en.event_type')
                == funcs.cast(EventTypes.NOTIFICATION.value, 'eventtypes'),
                funcs.NOT(V('en.is_deleted')),
            )

        return {
            'where': where_clause,
        }
