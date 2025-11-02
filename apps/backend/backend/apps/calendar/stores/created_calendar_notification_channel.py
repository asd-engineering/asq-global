"""
backend.apps.calendar.stores.created_calendar_notification_channel
"""

import functools

import asyncio

from backend.apps.account.models import AccountModel
from backend.apps.calendar.stores.protocols import (
    CalendarNotificationProtocol,
    CalendarClientProtocol,
)

from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedCalendarNotificationChannel(Flowable):
    """
    CalendarClientProtocol -> (
        CreatedCalendarNotificationChannel
    ) -> CalendarNotificationProtocol
    """

    # Inputs
    _calendar_client: CalendarClientProtocol

    async def output(self) -> CalendarNotificationProtocol:
        """
        Producing strongly typed output for other step-components.
        """

        account: AccountModel = self._request.get('account')
        account_id = account.account_id

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                functools.partial(
                    self._calendar_client.client.create_notification_channel,
                    callback_url=f'{settings.BACKEND_URL}/api/calendar/notification/{account_id}/',
                ),
            )
            # Notification channels are opened per single account ID.
            # The lifetime of the channel equals the lifetime of the account.
            # There's no need to close the channel since the account can not be removed or deleted yet.
        except Exception as exc:
            logger.error(
                f'Error in creating external calendar notification channel\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                error_text=str(exc),
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_meta={'account_id': account_id},
            ) from exc
        else:
            return CalendarNotificationProtocol(is_created=True)
