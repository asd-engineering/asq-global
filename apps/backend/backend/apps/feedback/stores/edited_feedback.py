"""
backend.apps.feedback.stores.edited_feedback
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.feedback.extractors.protocols import (
    ExtractedFeedbackUpdateFieldsProtocol,
    ExtractedFeedbackIdProtocol,
)
from backend.apps.feedback.models import FeedbackModel
from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.apps.image.stores.protocols import UploadedImageProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class EditedFeedback(Flowable, SQLReadingMixin, CacheMixin):
    """
    DBConnectedProtocol |
    ExtractedFeedbackUpdateFieldsProtocol |
    ExtractedFeedbackIdProtocol |
    UploadedImageProtocol -> (
        AddedFeedback
    ) -> FeedbacksProtocol
    """

    SQL_FILE_PATH: str = 'apps/feedback/queries/edit_feedback.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_feedback_id: ExtractedFeedbackIdProtocol
    _extracted_update_feedback_fields: ExtractedFeedbackUpdateFieldsProtocol
    _uploaded_image: UploadedImageProtocol

    async def output(self) -> FeedbacksProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            edited_feedback = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'feedback_fields': self._extracted_update_feedback_fields.feedback_fields.model_dump(),
                    'feedback_id': self._extracted_feedback_id.feedback_id,
                },
            ) from exc
        else:
            if not edited_feedback:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_text=f'Feedback with ID {self._extracted_feedback_id.feedback_id} not found',
                    error_meta={
                        'feedback_fields': self._extracted_update_feedback_fields.feedback_fields.model_dump(),
                        'feedback_id': self._extracted_feedback_id.feedback_id,
                    },
                )

            cache = self._request.app['redis']
            await self.invalidate_cache(
                cache=cache, key_pattern='get_all_feedbacks*'
            )

            return FeedbacksProtocol(
                feedbacks=[FeedbackModel(**edited_feedback)]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        feedback_id = funcs.cast(
            self._extracted_feedback_id.feedback_id, 'int'
        )
        avatar_url = funcs.cast(
            self._uploaded_image.upload_meta.get('url'), 'varchar'
        )
        avatar_image_id = funcs.cast(
            self._uploaded_image.upload_meta.get('fileId'), 'varchar'
        )
        user_name = funcs.cast(
            self._extracted_update_feedback_fields.feedback_fields.user_name,
            'varchar',
        )
        user_company_name = funcs.cast(
            self._extracted_update_feedback_fields.feedback_fields.user_company_name,
            'varchar',
        )
        user_company_position = funcs.cast(
            self._extracted_update_feedback_fields.feedback_fields.user_company_position,
            'varchar',
        )
        user_role = funcs.cast(
            self._extracted_update_feedback_fields.feedback_fields.user_role.value
            if self._extracted_update_feedback_fields.feedback_fields.user_role
            else None,
            'accountstates',
        )
        feedback = funcs.cast(
            self._extracted_update_feedback_fields.feedback_fields.feedback,
            'text',
        )
        is_avatar_changed = funcs.cast(
            self._extracted_update_feedback_fields.feedback_fields.is_avatar_changed,
            'boolean',
        )

        return {
            'avatar_image_id': avatar_image_id,
            'avatar_url': avatar_url,
            'feedback': feedback,
            'feedback_id': feedback_id,
            'is_avatar_changed': is_avatar_changed,
            'user_company_name': user_company_name,
            'user_company_position': user_company_position,
            'user_name': user_name,
            'user_role': user_role,
        }
