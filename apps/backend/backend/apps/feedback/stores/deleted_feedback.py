"""
backend.apps.feedback.stores.deleted_feedback
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.feedback.extractors.protocols import (
    ExtractedFeedbackIdProtocol,
)
from backend.apps.feedback.models import FeedbackModel
from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class DeletedFeedback(Flowable, SQLReadingMixin, CacheMixin):
    """
    DBConnectedProtocol |
    ExtractedFeedbackIdProtocol -> (
        DeletedFeedback
    ) -> FeedbacksProtocol
    """

    SQL_FILE_PATH: str = 'apps/feedback/queries/delete_feedback.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_feedback_id: ExtractedFeedbackIdProtocol

    async def output(self) -> FeedbacksProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            deleted_feedback = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'feedback_id': self._extracted_feedback_id.feedback_id,
                },
            ) from exc
        else:
            if not deleted_feedback:
                raise exceptions.RecordDeletingError(
                    entity=self.__class__.__name__,
                    error_text='Record not found',
                    error_key='feedback.not_exists',
                    error_meta={
                        'feedback_id': self._extracted_feedback_id.feedback_id,
                    },
                )

            cache = self._request.app['redis']
            await self.invalidate_cache(
                cache=cache, key_pattern='get_all_feedbacks*'
            )

            return FeedbacksProtocol(
                feedbacks=[FeedbackModel(**deleted_feedback)]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        feedback_id = funcs.cast(
            self._extracted_feedback_id.feedback_id, 'int'
        )

        return {
            'feedback_id': feedback_id,
        }
