"""
backend.apps.calendar.signals.synchronized
"""
from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.calendar.stores.protocols import (
    CalendarEventsProtocol,
    CalendarProtocol,
    CalendarNotificationProtocol,
)
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.reflow import Flowable


class SynchronizedNewCalendarSignal(Flowable):
    """
    CalendarEventsProtocol |
    CalendarProtocol -> ( SynchronizedNewCalendarSignal ) -> GraphOutroProtocol
    """

    # Inputs
    _created_calendar: CalendarProtocol
    _events: CalendarEventsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        synchronized_calendar = self._created_calendar.calendar

        response = (
            synchronized_calendar.model_dump() if synchronized_calendar else {}
        )
        return GraphOutroProtocol(response=response, is_ready=True)


class SynchronizedExistingCalendarSignal(Flowable):
    """
    CalendarProtocol |
    CalendarEventsProtocol |
    CalendarNotificationProtocol |
    SpacesAvailabilityProtocol |
    AnalyticsWebhookProtocol -> ( SynchronizedExistingCalendarSignal ) -> GraphOutroProtocol
    """

    # Inputs
    _analytics_webhook: AnalyticsWebhookProtocol
    _calendar_events: CalendarEventsProtocol
    _calendar_notification: CalendarNotificationProtocol
    _created_calendar: CalendarProtocol
    _spaces_availability: SpacesAvailabilityProtocol

    def is_active(self) -> bool:
        """
        Define the component readiness.
        """

        return hasattr(self, '_created_calendar')

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._created_calendar.calendar.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
