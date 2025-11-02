"""
backend.apps.event.stores.all_system_notifications
"""

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.event.models import EventModel
from backend.apps.event.stores.protocols import EventsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllSystemNotifications(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        AllSystemNotifications
    ) -> EventsProtocol
    """

    SQL_FILE_PATH: str = 'apps/event/queries/all_system_notifications.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> EventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            events = await self.run_query('fetch_b')
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return EventsProtocol(
                events=[EventModel(**event) for event in events]
            )
