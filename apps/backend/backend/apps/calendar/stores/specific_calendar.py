"""
backend.apps.calendar.stores.specific_calendar
"""

from typing import Any, Dict, List
import asyncio


from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.stores.protocols import (
    CalendarProtocol,
    CalendarClientProtocol,
)
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificExternalCalendarById(Flowable):
    """
    ExtractedCalendarRequestFieldsProtocol |
    CalendarClientProtocol -> (
        SpecificExternalCalendarById
    ) -> CalendarProtocol
    """

    # Inputs
    _calendar_client: CalendarClientProtocol
    _extracted_calendar_request_fields: ExtractedCalendarRequestFieldsProtocol

    async def output(self) -> CalendarProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._extracted_calendar_request_fields.calendar_request_fields.calendar_id
        ):
            return CalendarProtocol(calendar=None)

        try:
            loop = asyncio.get_event_loop()
            calendars = await loop.run_in_executor(
                None,
                self._calendar_client.client.list_calendars,
            )
        except Exception as exc:
            logger.error(
                f'Error reading specific external calendar\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_type=exceptions.ErrorTypes.SYSTEM,
            ) from exc
        else:
            calendar = await self._get_calendar(
                calendars,
                self._extracted_calendar_request_fields.calendar_request_fields.calendar_id,
            )
            return CalendarProtocol(calendar=calendar)

    @staticmethod
    async def _get_calendar(calendars: List[Dict[str, Any]], calendar_id: str):
        """
        Get calendar with the specified ID from the list of retrieved user calendars.
        """

        lookup_calendar = None
        for calendar in calendars:
            if calendar.get('calendar_id') == calendar_id:
                lookup_calendar = calendar
        return lookup_calendar
