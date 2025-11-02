"""
backend.apps.event.resources.email_delivery_webhook
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.event.extractors.extracted_email_webhook_details import (
    ExtractedEmailWebhookDetails,
)
from backend.apps.event.signals.read import Read
from backend.apps.event.stores.updated_task_queue import UpdatedTaskQueue
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class EmailDeliveryWebhook:
    """
    Mixin which adds an action to react on the email delivery events
    """

    @action(
        r'event/email-delivery/',
        'POST',
        permissions=AllowAny,
    )
    async def set_delivery_status(self, request: web.Request) -> web.Response:
        """
        Receives the event push notification and modifies the related task_queue record.
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._updating_flow(connection, request).resolved(intro)
            ),
            request.app['pool'],
            global_transaction=True,
        )

        if outro.is_ready and outro.response is not None:
            return outro.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @staticmethod
    def _updating_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_email_webhook_details': ExtractedEmailWebhookDetails(),
                    'read': Read(),
                    'updated_task_queue': UpdatedTaskQueue(),
                }
            )
            .with_relations(
                {
                    'read': {
                        'updated_task_queue': [
                            'extracted_email_webhook_details',
                            'db_connected',
                        ],
                    }
                }
            )
        )
