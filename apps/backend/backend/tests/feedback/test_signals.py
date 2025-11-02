"""
backend.tests.feedback.test_signals
"""

import pytest

from backend.apps.account.types import UserRoleStates
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.feedback.models import FeedbackModel
from backend.apps.feedback.signals.listed import Listed
from backend.apps.feedback.signals.read import Read
from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.apps.image.stores.protocols import StorageDeletedFilesProtocol

FEEDBACK = {
    'feedback_id': 1,
    'feedback': 'Some text',
    'user_name': 'John Doe',
    'user_company_name': 'Company',
    'user_company_position': None,
    'avatar_url': None,
    'user_role': UserRoleStates.BOOKER.value,
}


@pytest.mark.asyncio
class TestSignals:
    @staticmethod
    def _get_feedbacks_protocol():
        return FeedbacksProtocol(
            feedbacks=[FeedbackModel.model_validate(FEEDBACK)]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                Listed,
                '_get_feedbacks_protocol',
                GraphOutroProtocol,
            ),
            (
                Read,
                '_get_feedbacks_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        storage_deleted_files_protocol = StorageDeletedFilesProtocol(
            are_files_deleted=True
        )
        signal_.input(storage_deleted_files_protocol)
        assert not signal_.is_active()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert result.is_ready
