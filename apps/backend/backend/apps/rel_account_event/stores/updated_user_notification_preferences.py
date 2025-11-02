"""
backend.apps.rel_account_event.stores.updated_user_notification_preferences
"""

from typing import Any, Dict, Optional

from buildpg import funcs, Values, MultipleValues

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.rel_account_event.extractors.protocols import (
    ExtractedUserNotificationPreferencesProtocol,
)
from backend.apps.rel_account_event.models import UserEventModel
from backend.apps.rel_account_event.stores.protocols import UserEventsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedUserNotificationPreferences(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedUserNotificationPreferencesProtocol -> (
        UpdatedUserNotificationPreferences
    ) -> UserEventsProtocol
    """

    SQL_FILE_PATH: str = 'apps/rel_account_event/queries/update_user_notification_preferences.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_user_notification_preferences: ExtractedUserNotificationPreferencesProtocol

    async def output(self) -> UserEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        account_id = sql_values.pop('account_id')
        values = sql_values.get('values')
        if not values:
            # nothing to update
            return UserEventsProtocol(events=[])

        if not account_id:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='No request account available',
            )

        try:
            events = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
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
        account_id = account.account_id if account else None
        account_state = (
            funcs.cast(account.account_state, 'accountstate')
            if account
            else None
        )
        events = self._extracted_user_notification_preferences.notifications
        values = [
            Values(
                account_id=funcs.cast(account_id, 'int'),
                event_id=funcs.cast(event.event_id, 'int'),
                is_enabled=funcs.cast(event.is_enabled, 'boolean'),
            )
            for event in events
        ]
        if events:
            multiple_values = MultipleValues(*values)
        else:
            multiple_values = []

        return {
            'account_id': account_id,
            'account_state': account_state,
            'values': multiple_values,
        }
