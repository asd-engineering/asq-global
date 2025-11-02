"""
backend.apps.feedback.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.apps.image.stores.protocols import StorageDeletedFilesProtocol
from backend.reflow import Flowable


class Read(Flowable):
    """
    FeedbacksProtocol |
    StorageDeletedFilesProtocol -> ( Read ) -> GraphOutroProtocol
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

        feedback = self._feedbacks.feedbacks[0]
        response = feedback.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
