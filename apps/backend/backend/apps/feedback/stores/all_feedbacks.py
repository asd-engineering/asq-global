"""
backend.apps.feedback.stores.all_feedbacks
"""

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.feedback.models import FeedbackModel
from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllFeedbacks(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( AllFeedbacks ) -> VenueTagsProtocol
    """

    SQL_FILE_PATH: str = 'apps/feedback/queries/all_feedbacks.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> FeedbacksProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            feedbacks = await self.run_query('fetch_b')
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return FeedbacksProtocol(
                feedbacks=[FeedbackModel(**feedback) for feedback in feedbacks]
            )
