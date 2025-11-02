"""
backend.apps.calendar.extractors.extracted_calendar_fields
"""

from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.validators.models import CalendarRequestFields
from backend.reflow import Flowable


class ExtractedCalendarRequestFields(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedCalendarRequestFields
    ) -> ExtractedCalendarRequestFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCalendarRequestFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = self._graph_intro.request.get('input', {})

        if not fields:
            fields['auth_code'] = self._graph_intro.request.get('auth_code')
            fields['calendar_id'] = self._graph_intro.request.get(
                'calendar_id'
            )
            fields['space_id'] = self._graph_intro.request.get('space_id')
            fields['has_rollback_selected'] = self._graph_intro.request.get(
                'has_rollback_selected'
            )
            fields['provider_name'] = self._graph_intro.request.get(
                'provider_name'
            )
            fields['state_token'] = self._graph_intro.request.get(
                'state_token'
            )

        return ExtractedCalendarRequestFieldsProtocol(
            calendar_request_fields=fields
        )


class ExtractedCalendarRequestFields_(Flowable):
    """
    IntroProtocol -> (
        ExtractedCalendarRequestFields_
    ) -> ExtractedCalendarRequestFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedCalendarRequestFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            request_body = await self._intro.request.json()
            fields = {
                'auth_code': request_body.get('auth_code'),
                'calendar_id': request_body.get('calendar_id'),
                'space_id': request_body.get('space_id'),
                'provider_name': request_body.get('provider_name'),
                'state_token': request_body.get('state_token'),
                'has_rollback_selected': request_body.get(
                    'has_rollback_selected'
                ),
            }
        except Exception:
            fields = {}

        return ExtractedCalendarRequestFieldsProtocol(
            calendar_request_fields=CalendarRequestFields(**fields)
        )
