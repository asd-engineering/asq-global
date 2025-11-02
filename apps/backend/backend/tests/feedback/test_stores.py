"""
backend.tests.feedback.test_stores
"""

import pytest

from backend.apps.account.types import UserRoleStates
from backend.apps.feedback.extractors.protocols import (
    ExtractedFeedbackIdProtocol,
    ExtractedFeedbackFieldsProtocol,
    ExtractedFeedbackUpdateFieldsProtocol,
)
from backend.apps.feedback.stores.added_feedback import AddedFeedback
from backend.apps.feedback.stores.all_feedbacks import AllFeedbacks
from backend.apps.feedback.stores.deleted_feedback import DeletedFeedback
from backend.apps.feedback.stores.edited_feedback import EditedFeedback
from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.apps.feedback.validators.models import (
    FeedbackFieldsModel,
    FeedbackUpdateFieldsModel,
)
from backend.apps.image.stores.protocols import UploadedImageProtocol
from backend.tests.conftest import not_raises
from backend.utils.exceptions import RecordDeletingError, NotFoundError
from backend.utils.requests_mocks import MOCKED_UPLOAD_IMAGE_RESPONSE


@pytest.mark.asyncio
class TestAllFeedbacks:
    @pytest.mark.parametrize(
        'test_case',
        ['has_feedbacks', 'has_no_feedbacks'],
    )
    async def test_all_feedbacks(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = AllFeedbacks()

        store.input(db_protocol_rollback)
        assert store.is_active()

        if test_case == 'has_no_feedbacks':
            await conn.execute(
                """
                delete from feedback;
                """
            )

        result = await store.output()

        assert isinstance(result, FeedbacksProtocol)
        assert bool(result.feedbacks) == (test_case == 'has_feedbacks')


@pytest.mark.asyncio
class TestDeletedFeedback:
    @staticmethod
    async def _get_feedback_id(conn):
        return await conn.fetchval(
            """
            select  f.feedback_id
            from    feedback f
            order by random()
            limit   1;
            """
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('feedback_deleted', not_raises(Exception)),
            ('wrong_feedback_id', pytest.raises(RecordDeletingError)),
        ],
    )
    async def test_deleted_feedback(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = DeletedFeedback(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'feedback_deleted':
            feedback_id = await self._get_feedback_id(conn)
        else:
            feedback_id = 999

        extracted_feedback_id_protocol = ExtractedFeedbackIdProtocol(
            feedback_id=feedback_id
        )
        store.input(extracted_feedback_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, FeedbacksProtocol)
            assert len(result.feedbacks) == 1
            assert result.feedbacks[0].feedback_id == feedback_id

            if test_case == 'feedback_deleted':
                assert not await conn.fetchval(
                    """
                    select  f.feedback_id
                    from    feedback f
                    where   f.feedback_id = $1;
                    """,
                    feedback_id,
                )


@pytest.mark.asyncio
class TestAddedFeedback:
    @staticmethod
    async def _get_feedback_id(conn):
        return await conn.fetchval(
            """
            select  f.feedback_id
            from    feedback f
            order by random()
            limit   1;
            """
        )

    async def test_added_feedback(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
    ):
        store = AddedFeedback(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_feedback_fields_protocol = ExtractedFeedbackFieldsProtocol(
            feedback_fields=FeedbackFieldsModel.model_validate(
                {
                    'user_name': 'Test',
                    'user_role': UserRoleStates.BOOKER,
                    'feedback': 'Feedback',
                }
            )
        )
        store.input(extracted_feedback_fields_protocol)
        assert not store.is_active()

        mocked_imagekit_response = MOCKED_UPLOAD_IMAGE_RESPONSE.get(
            'response'
        ).copy()
        uploaded_image_protocol = UploadedImageProtocol(
            upload_meta=mocked_imagekit_response
        )
        store.input(uploaded_image_protocol)
        assert store.is_active()

        result = await store.output()

        assert isinstance(result, FeedbacksProtocol)
        assert len(result.feedbacks) == 1
        assert result.feedbacks[0].user_name == 'Test'
        assert result.feedbacks[0].user_role == UserRoleStates.BOOKER
        assert result.feedbacks[0].feedback == 'Feedback'
        assert result.feedbacks[
            0
        ].avatar_image_id == mocked_imagekit_response.get('fileId')
        assert result.feedbacks[0].avatar_url == mocked_imagekit_response.get(
            'url'
        )


@pytest.mark.asyncio
class TestEditedFeedback:
    @staticmethod
    def _get_extracted_feedback_update_fields_protocol(test_case):
        fields = {'is_avatar_changed': False}

        if test_case == 'only_user_name_updated':
            fields['user_name'] = 'New name'
        elif test_case == 'only_user_company_name_updated':
            fields['user_company_name'] = 'New company name'
        elif test_case == 'only_avatar_updated':
            fields['is_avatar_changed'] = True

        return ExtractedFeedbackUpdateFieldsProtocol(
            feedback_fields=FeedbackUpdateFieldsModel.model_validate(fields)
        )

    @staticmethod
    def _get_uploaded_image_protocol(test_case):
        mocked_imagekit_response = {}

        if test_case == 'only_avatar_updated':
            mocked_imagekit_response = MOCKED_UPLOAD_IMAGE_RESPONSE.get(
                'response'
            ).copy()

        return UploadedImageProtocol(upload_meta=mocked_imagekit_response)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('only_user_name_updated', not_raises(Exception)),
            ('only_user_company_name_updated', not_raises(Exception)),
            ('only_avatar_updated', not_raises(Exception)),
            ('wrong_feedback_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_edited_feedback(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        feedback = await conn.fetchrow(
            """
            select  f.*
            from    feedback f
            order by random()
            limit   1;
            """
        )
        assert feedback
        feedback_id = (
            99999
            if test_case == 'wrong_feedback_id'
            else feedback['feedback_id']
        )

        store = EditedFeedback(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_feedback_update_fields_protocol = (
            self._get_extracted_feedback_update_fields_protocol(test_case)
        )
        store.input(extracted_feedback_update_fields_protocol)
        assert not store.is_active()

        extracted_feedback_id_protocol = ExtractedFeedbackIdProtocol(
            feedback_id=feedback_id
        )
        store.input(extracted_feedback_id_protocol)
        assert not store.is_active()

        uploaded_image_protocol = self._get_uploaded_image_protocol(test_case)
        store.input(uploaded_image_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, FeedbacksProtocol)
            assert len(result.feedbacks) == 1

            edited_feedback = result.feedbacks[0]

            if test_case == 'only_user_name_updated':
                assert edited_feedback.user_name == 'New name'
                assert not edited_feedback.user_company_name
                assert not edited_feedback.user_company_position
                assert edited_feedback.user_role == feedback['user_role']
                assert edited_feedback.feedback_id == feedback_id
                assert (
                    edited_feedback.avatar_image_id
                    == feedback['avatar_image_id']
                )
                assert (
                    edited_feedback.avatar_image_id
                    == feedback['avatar_image_id']
                )
                assert edited_feedback.avatar_url == feedback['avatar_url']
            elif test_case == 'only_user_company_name_updated':
                assert edited_feedback.user_company_name == 'New company name'
                assert edited_feedback.user_name == feedback['user_name']
                assert not edited_feedback.user_company_position
                assert edited_feedback.user_role == feedback['user_role']
                assert edited_feedback.feedback_id == feedback_id
                assert (
                    edited_feedback.avatar_image_id
                    == feedback['avatar_image_id']
                )
                assert (
                    edited_feedback.avatar_image_id
                    == feedback['avatar_image_id']
                )
                assert edited_feedback.avatar_url == feedback['avatar_url']
            else:
                assert edited_feedback.avatar_url
                assert not edited_feedback.avatar_image_id
