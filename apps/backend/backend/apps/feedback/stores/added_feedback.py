"""
backend.apps.feedback.stores.added_feedback
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.feedback.extractors.protocols import (
    ExtractedFeedbackFieldsProtocol,
)
from backend.apps.feedback.models import FeedbackModel
from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.apps.image.stores.protocols import UploadedImageProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AddedFeedback(Flowable, SQLReadingMixin, CacheMixin):
    """
    DBConnectedProtocol |
    ExtractedFeedbackFieldsProtocol |
    UploadedImageProtocol -> (
        AddedFeedback
    ) -> FeedbacksProtocol
    """

    SQL_FILE_PATH: str = 'apps/feedback/queries/add_new_feedback.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_feedback_fields: ExtractedFeedbackFieldsProtocol
    _uploaded_image: UploadedImageProtocol

    async def output(self) -> FeedbacksProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            added_feedback = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'feedback_fields': self._extracted_feedback_fields.feedback_fields.model_dump(),
                },
            ) from exc
        else:
            cache = self._request.app['redis']
            await self.invalidate_cache(
                cache=cache, key_pattern='get_all_feedbacks*'
            )

            return FeedbacksProtocol(
                feedbacks=[FeedbackModel(**added_feedback)]
                if added_feedback
                else []
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        avatar_url = funcs.cast(
            self._uploaded_image.upload_meta.get('url'), 'varchar'
        )
        avatar_image_id = funcs.cast(
            self._uploaded_image.upload_meta.get('fileId'), 'varchar'
        )
        user_name = funcs.cast(
            self._extracted_feedback_fields.feedback_fields.user_name,
            'varchar',
        )
        user_company_name = funcs.cast(
            self._extracted_feedback_fields.feedback_fields.user_company_name,
            'varchar',
        )
        user_company_position = funcs.cast(
            self._extracted_feedback_fields.feedback_fields.user_company_position,
            'varchar',
        )
        user_role = funcs.cast(
            self._extracted_feedback_fields.feedback_fields.user_role.value,
            'accountstates',
        )
        feedback = funcs.cast(
            self._extracted_feedback_fields.feedback_fields.feedback, 'text'
        )

        return {
            'avatar_image_id': avatar_image_id,
            'avatar_url': avatar_url,
            'feedback': feedback,
            'user_company_name': user_company_name,
            'user_company_position': user_company_position,
            'user_name': user_name,
            'user_role': user_role,
        }
