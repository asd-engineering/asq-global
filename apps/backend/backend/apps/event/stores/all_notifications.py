"""
backend.apps.event.stores.all_notifications
"""

from typing import List, Any, Dict

from asyncpg import Record
from buildpg import funcs, V, Values

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.event.models import EventNotification
from backend.apps.event.stores.protocols import EventNotificationsProtocol
from backend.apps.event.types import EventNames
from backend.apps.role.role_type import RoleType
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllNotifications(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol -> (
        AllNotifications
    ) -> EventNotificationsProtocol
    """

    SQL_FILE_PATH: str = 'apps/event/queries/all_notifications.sql'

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
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            filtered_notifications = self._filter_notifications(
                self._request.get('account'), notifications
            )
            return EventNotificationsProtocol(
                event_notifications=filtered_notifications
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        is_host_mode = account.account_state == UserRoleStates.VENDOR.value
        if is_host_mode:
            where_clause = self._generate_where_clause_for_host_mode(account)
        else:
            where_clause = self._generate_where_clause_for_guest_mode(account)

        return {
            'where': where_clause,
        }

    @staticmethod
    def _generate_where_clause_for_host_mode(account: AccountModel) -> str:
        """
        `where` clause for requests in host mode.
        The current user is in a VENDOR mode.
        The events list will contain all the organisation related events.

        If the user is an organisation owner, the team member specific events are excluded.
        """

        is_organisation_owner = account.role_type == RoleType.OWNER.value
        where_clause = funcs.AND(
            funcs.NOT(V('en.is_deleted')),
            funcs.NOT(V('en.is_read')),
            V('en.organisation_id') == account.organisation_id
            if account.organisation_id
            else True,
            V('en.account_id') == account.account_id,
        )

        if is_organisation_owner:
            team_member_events = [
                EventNames.TEAM_MEMBER_INVITED.value,
            ]

            where_clause = funcs.AND(
                where_clause,
                funcs.NOT(V('en.event_name').in_(Values(*team_member_events))),
            )

        return where_clause

    @staticmethod
    def _generate_where_clause_for_guest_mode(account: AccountModel) -> str:
        """
        `where` clause for requests in guest mode.
        The current user is in a GUEST mode.
        The events list will contain only the current user related records with all the host events excluded.
        """

        host_events = [
            EventNames.DAY_OVERVIEW.value,
            EventNames.BOOKING_CANCELED_BY_CUSTOMER.value,
            EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITH_REFUND.value,
            EventNames.BOOKING_CANCELED_BY_CUSTOMER_WITHOUT_REFUND.value,
            EventNames.BOOKING_REQUEST_EXPIRED_FOR_HOST.value,
            EventNames.CHANGE_REQUEST_CREATED_FOR_HOST.value,
            EventNames.CHANGE_REQUEST_CANCELLED_BY_CUSTOMER.value,
            EventNames.CHANGE_REQUEST_EXPIRED_FOR_HOST.value,
            EventNames.FIRST_VENUE_CREATED.value,
            EventNames.FIRST_SPACE_CREATED.value,
            EventNames.PAYOUT_DETAILS_SUBMITTED.value,
            EventNames.SPACE_ACTIVATED.value,
            EventNames.TEAM_MEMBER_INVITED.value,
            EventNames.PROSPECT_REQUEST_APPROVED_FOR_HOST.value,
            EventNames.ORGANISATION_BANNED.value,
            EventNames.ORGANISATION_RATING_CRITICAL.value,
        ]

        return funcs.AND(
            V('en.account_id') == account.account_id,
            V('en.organisation_id').is_(V('null')),
            funcs.NOT(V('en.event_name').in_(Values(*host_events))),
            funcs.NOT(V('en.is_deleted')),
            funcs.NOT(V('en.is_read')),
        )

    def _filter_notifications(
        self, account: AccountModel, notifications: List[Record]
    ) -> List[EventNotification]:
        """
        Additional filter for notifications depending on the user details.
        When a specific venue is selected in the dropdown, events are filtered by the venue only (except general
        events, like update profile details).
        """

        venue_id = self._extracted_venue_id.venue_id
        filtered_notifications = []
        is_guest_mode = account.account_state == UserRoleStates.BOOKER.value

        for notification in notifications:
            # filter notifications for other venues (if not global)
            if (
                venue_id is not None
                and notification['venue_id'] != venue_id
                and not is_guest_mode
                and not notification['is_global']
            ):
                continue

            filtered_notifications.append(EventNotification(**notification))

        return filtered_notifications
