"""
backend.apps.feedback.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.apps.image.stores.protocols import StorageDeletedFilesProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    FeedbacksProtocol |
    StorageDeletedFilesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _feedbacks: FeedbacksProtocol
    _storage_deleted_files: StorageDeletedFilesProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return (
            hasattr(self, '_feedbacks')
            and self._feedbacks.feedbacks is not None
        )

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            feedback.model_dump() for feedback in self._feedbacks.feedbacks
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
