"""
backend.apps.event.stores.updated_task_queue
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.event.extractors.protocols import (
    ExtractedEmailWebhookDetailsProtocol,
)
from backend.apps.event.stores.protocols import TaskQueueProtocol
from backend.apps.event.types import EmailRecordTypes
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedTaskQueue(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedEmailWebhookDetailsProtocol -> (
        UpdatedTaskQueue
    ) -> TaskQueueProtocol
    """

    SQL_FILE_PATH: str = 'apps/event/queries/update_task_queue.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_email_details: ExtractedEmailWebhookDetailsProtocol

    async def output(self) -> TaskQueueProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_email_details.webhook_details.Metadata.get(
            'task_queue_id'
        ):
            return TaskQueueProtocol(is_updated=False)

        sql_values = self._prepare_sql_values()

        try:
            is_updated = await self.run_query('fetchval_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'email_details': self._extracted_email_details.webhook_details,
                },
            ) from exc
        else:
            return TaskQueueProtocol(is_updated=bool(is_updated))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        is_delivered = funcs.cast(
            (
                self._extracted_email_details.webhook_details.DeliveredAt
                and self._extracted_email_details.webhook_details.RecordType
                == EmailRecordTypes.DELIVERY
            )
            or None,
            'boolean',
        )
        is_bounced = funcs.cast(
            (
                self._extracted_email_details.webhook_details.RecordType
                == EmailRecordTypes.BOUNCE
            )
            or None,
            'boolean',
        )
        is_opened = funcs.cast(
            (
                self._extracted_email_details.webhook_details.RecordType
                == EmailRecordTypes.OPEN
            )
            or None,
            'boolean',
        )
        message_id = funcs.cast(
            self._extracted_email_details.webhook_details.MessageID, 'varchar'
        )
        task_queue_id = funcs.cast(
            int(
                self._extracted_email_details.webhook_details.Metadata.get(
                    'task_queue_id'
                )
            ),
            'int',
        )

        return {
            'is_bounced': is_bounced,
            'is_delivered': is_delivered,
            'is_opened': is_opened,
            'message_id': message_id,
            'task_queue_id': task_queue_id,
        }
