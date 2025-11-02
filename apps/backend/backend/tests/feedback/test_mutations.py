"""
backend.tests.feedback.test_mutations
"""

import http

import pytest

from backend.apps.account.types import UserRoleStates
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestDeleteFeedbackMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/feedback/queries/delete_feedback.gql'

    @staticmethod
    async def _get_feedback_id(conn):
        feedback_id = await conn.fetchval(
            """
            select  f.feedback_id
            from    feedback f
            order by random()
            limit   1;
            """
        )
        assert feedback_id
        return feedback_id

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_is_admin',
            'user_is_not_admin',
        ],
    )
    async def test_delete_venue_tag_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        feedback_id = await self._get_feedback_id(conn)

        account = account_protocol.account
        if test_case == 'user_is_admin':
            account.is_admin = True

        ttftt_engine_context['req']['account'] = account
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'feedback_id': feedback_id,
            },
        )

        if test_case == 'user_is_not_admin':
            assert result.get('errors') is not None
            assert (
                result['errors'][0]['status_code'] == http.HTTPStatus.FORBIDDEN
            )
            assert not result['data']
        else:
            assert result.get('errors') is None
            assert result['data']['delete_feedback'] is not None


@pytest.mark.asyncio
class TestAddFeedbackMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/feedback/queries/add_feedback.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_is_admin',
            'user_is_not_admin',
        ],
    )
    async def test_add_venue_tag_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        account = account_protocol.account
        if test_case == 'user_is_admin':
            account.is_admin = True

        ttftt_engine_context['req']['account'] = account
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'user_name': 'Test',
                'user_role': UserRoleStates.VENDOR.value,
                'feedback': 'Feedback',
            },
        )

        if test_case == 'user_is_not_admin':
            assert result.get('errors') is not None
            assert (
                result['errors'][0]['status_code'] == http.HTTPStatus.FORBIDDEN
            )
            assert not result['data']
        else:
            assert result.get('errors') is None
            assert result['data']['add_feedback'] is not None
            assert result['data']['add_feedback']['user_name'] == 'Test'


@pytest.mark.asyncio
class TestEditFeedbackMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/feedback/queries/edit_feedback.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_is_admin',
            'user_is_not_admin',
        ],
    )
    async def test_edit_venue_tag_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        feedback_id = await conn.fetchval(
            """
            select  f.feedback_id
            from    feedback f
            order by random()
            limit   1;
            """
        )
        assert feedback_id

        account = account_protocol.account
        if test_case == 'user_is_admin':
            account.is_admin = True

        ttftt_engine_context['req']['account'] = account
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'feedback_id': feedback_id,
                'is_avatar_changed': False,
                'user_name': 'Test',
            },
        )

        if test_case == 'user_is_not_admin':
            assert result.get('errors') is not None
            assert (
                result['errors'][0]['status_code'] == http.HTTPStatus.FORBIDDEN
            )
            assert not result['data']
        else:
            assert result.get('errors') is None
            assert result['data']['edit_feedback'] is not None
            assert result['data']['edit_feedback']['user_name'] == 'Test'
            assert (
                result['data']['edit_feedback']['feedback_id'] == feedback_id
            )
