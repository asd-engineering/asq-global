"""
backend.apps.calendar.stores.created_auth_code_link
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


class CreatedAuthCodeLink(Flowable):
    """
    ExtractedCalendarRequestFieldsProtocol |
    CalendarClientProtocol |
    SpaceProtocol -> (
        CreatedAuthCodeLink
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

        request_fields = self._extracted_fields.calendar_request_fields
        provider_name = request_fields.provider_name
        if not provider_name:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                error_text='Provider name is not provided',
                error_meta={'provider_name': provider_name},
                entity='calendar',
            )

        space = self._space.space
        if not space:
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                error_text='Space not found',
                error_meta={'space': space.model_dump() if space else space},
                entity='calendar',
            )

        client = self._calendar_client.client
        redirect_url = f'{settings.SITE_URL}{settings.CALENDAR_AUTH_REDIRECT_URL}'  # http://asq.global/bookings/vendor
        state_token = jwt.encode(
            {
                # provider name is needed for the frontend, do not remove from state token
                'provider_name': provider_name.value,
                'space_id': space.space_id,
                'venue_id': space.venue_id,
            },
            settings.CALENDAR_STATE_SECRET,
        )

        loop = asyncio.get_event_loop()

        try:
            auth_code_link = await loop.run_in_executor(
                None,
                functools.partial(
                    client.user_auth_link,
                    redirect_uri=redirect_url,
                    scope='read_write',
                    state=state_token,
                    provider_name=provider_name.value,
                    avoid_linking=True,
                ),
            )
        except Exception as exc:
            logger.error(
                f'Error in creating auth code link\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_text=str(exc),
                error_meta={'redirect_url': redirect_url},
                entity=self.__class__.__name__,
            ) from exc

        return AuthCodeLinkProtocol(auth_code_link=auth_code_link)
