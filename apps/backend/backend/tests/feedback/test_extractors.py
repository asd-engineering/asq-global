"""
backend.tests.feedback.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.account.types import UserRoleStates
from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.feedback.extractors.extracted_feedback_fields import (
    ExtractedFeedbackFields,
    ExtractedFeedbackUpdateFields,
)
from backend.apps.feedback.extractors.extracted_feedback_id import (
    ExtractedFeedbackId,
)
from backend.apps.feedback.extractors.protocols import (
    ExtractedFeedbackIdProtocol,
    ExtractedFeedbackFieldsProtocol,
    ExtractedFeedbackUpdateFieldsProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedFeedbackId:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        if test_case == 'feedback_id_in_request':
            req['feedback_id'] = 1

        context = {}
        if test_case == 'feedback_id_in_context':
            context['feedback_id'] = 1

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('feedback_id_in_request', not_raises(Exception)),
            ('feedback_id_in_context', not_raises(Exception)),
            ('no_feedback_id_provided', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_feedback_id(self, test_case, expected_error):
        extractor = ExtractedFeedbackId()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedFeedbackIdProtocol)
            assert result.feedback_id


@pytest.mark.asyncio
class TestExtractedFeedbackFields:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        req['user_name'] = 'Test User'
        req['user_company_name'] = 'Test Company'
        req['user_company_position'] = 'Test Job Title'
        req['user_role'] = UserRoleStates.BOOKER
        req['feedback'] = 'Feedback'

        if test_case == 'user_name_too_long':
            req['user_name'] = 'a' * 31
        if test_case == 'user_company_name_too_long':
            req['user_company_name'] = 'a' * 31
        if test_case == 'user_company_position_too_long':
            req['user_company_position'] = 'a' * 31
        if test_case == 'feedback_too_long':
            req['feedback'] = 'a' * 501
        if test_case == 'no_user_name':
            del req['user_name']
        if test_case == 'empty_company_name':
            req['user_company_name'] = None
        if test_case == 'code_injection':
            req['feedback'] = '<script>alert("test")</script>'

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('all_good', not_raises(Exception)),
            ('empty_company_name', not_raises(Exception)),
            ('user_name_too_long', pytest.raises(ValidationError)),
            ('user_company_name_too_long', pytest.raises(ValidationError)),
            ('user_company_position_too_long', pytest.raises(ValidationError)),
            ('feedback_too_long', pytest.raises(ValidationError)),
            ('no_user_name', pytest.raises(ValidationError)),
            ('code_injection', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_feedback_fields(self, test_case, expected_error):
        extractor = ExtractedFeedbackFields()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedFeedbackFieldsProtocol)
            assert result.feedback_fields.feedback
            assert result.feedback_fields.user_name
            assert result.feedback_fields.user_role


@pytest.mark.asyncio
class TestExtractedFeedbackUpdateFields:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['user_name'] = 'New name'
        req['is_avatar_changed'] = False

        if test_case == 'code_injection':
            req['user_company_name'] = '<script>alert("test")</script>'
        if test_case == 'empty_user_name':
            del req['user_name']

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('new_user_name_provided', not_raises(Exception)),
            ('empty_user_name', not_raises(Exception)),
            ('code_injection', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_feedback_update_fields(
        self,
        test_case,
        expected_error,
    ):
        extractor = ExtractedFeedbackUpdateFields()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedFeedbackUpdateFieldsProtocol)
            assert not result.feedback_fields.user_company_name
            assert not result.feedback_fields.user_company_position
            assert not result.feedback_fields.user_role
            assert not result.feedback_fields.feedback
            assert not result.feedback_fields.is_avatar_changed

            if test_case == 'new_user_name_provided':
                assert result.feedback_fields.user_name == 'New name'
            else:
                assert not result.feedback_fields.user_name
