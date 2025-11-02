"""
backend.apps.calendar.stores.extended_calendar_permissions
"""

import asyncio
import functools

import jwt

from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.stores.protocols import (
    AuthCodeLinkProtocol,
    CalendarClientProtocol,
)
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtendedCalendarPermissionsLink(Flowable):
    """
    ExtractedCalendarRequestFieldsProtocol |
    CalendarClientProtocol |
    SpaceProtocol -> (
        ExtendedCalendarPermissionsLink
    ) -> AuthCodeLinkProtocol
    """

    # Inputs
    _calendar_client: CalendarClientProtocol
    _extracted_fields: ExtractedCalendarRequestFieldsProtocol
    _space: SpaceProtocol

    async def output(self) -> AuthCodeLinkProtocol:
        """
        Producing strongly typed output for other step-components
        """

        redirect_url = f'{settings.SITE_URL}{settings.CALENDAR_AUTH_REDIRECT_URL}'  # http://asq.global/bookings/vendor
        state_token = jwt.encode(
            {
                'extended_permissions': True,
                'space_id': self._space.space.space_id,
                'venue_id': self._space.space.venue_id,
            },
            settings.CALENDAR_STATE_SECRET,
        )
        permissions = (
            {
                'calendar_id': self._extracted_fields.calendar_request_fields.calendar_id,
                'permission_level': 'unrestricted',
            },
        )

        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                functools.partial(
                    self._calendar_client.client.elevated_permissions,
                    permissions=permissions,
                    redirect_uri=f'{redirect_url}/?state={state_token}',
                ),
            )

            permissions_link = response.get('url')
        except Exception as exc:
            logger.error(
                f'Error in external calendar permissions evelation\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_text=str(exc),
                error_meta={
                    'redirect_url': redirect_url,
                    'permissions': permissions,
                },
                entity=self.__class__.__name__,
            ) from exc
        else:
            return AuthCodeLinkProtocol(auth_code_link=permissions_link)
