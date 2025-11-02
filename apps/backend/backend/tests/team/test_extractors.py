"""
backend.tests.team.test_extractors
"""

import uuid
import base64

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.account.extractors.protocols import (
    ExtractedTokenProtocol,
)
from backend.apps.base.protocols import (
    GraphIntroProtocol,
)
from backend.apps.team.extractors.extracted_email import ExtractedEmail
from backend.apps.team.extractors.extracted_emails import ExtractedEmails

from backend.apps.team.extractors.protocols import (
    ExtractedEmailsProtocol,
    ExtractedEmailProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _get_graph_intro_protocol(fields=None):
        req = make_mocked_request('GET', '/')
        req['emails'] = fields.get('emails')
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @staticmethod
    def _get_graph_intro_extract_email_protocol(fields=None):
        req = make_mocked_request('GET', '/')
        req['email'] = fields.get('email')
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @staticmethod
    def _generate_token(vendor_id, email):
        return base64.b64encode(
            f'{uuid.uuid4().hex}:{vendor_id}:{email}'.encode()
        ).decode()

    @staticmethod
    def _get_extracted_query_token_protocol(token):
        return ExtractedTokenProtocol(token=token)

    @pytest.mark.parametrize(
        'extractor_class,intro_func,fields,expected_error',
        [
            (
                ExtractedEmails,
                '_get_graph_intro_protocol',
                {'emails': ['test@gmail.com']},
                not_raises(ValidationError),
            ),
            (
                ExtractedEmails,
                '_get_graph_intro_protocol',
                {'emails': 'sdgs'},
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_emails(
        self,
        extractor_class,
        intro_func,
        fields,
        expected_error,
    ):
        with expected_error:
            extractor = extractor_class()

            intro_protocol = getattr(self, intro_func)(fields)
            extractor.input(intro_protocol)
            assert extractor.is_active()
            result = await extractor.output()
            assert isinstance(result, ExtractedEmailsProtocol)

    @pytest.mark.parametrize(
        'extractor_class,intro_func,fields,expected_error',
        [
            (
                ExtractedEmail,
                '_get_graph_intro_extract_email_protocol',
                {'email': 'test@gmail.com'},
                not_raises(ValidationError),
            ),
            (
                ExtractedEmail,
                '_get_graph_intro_extract_email_protocol',
                {'email': 'sdgs'},
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_email(
        self,
        extractor_class,
        intro_func,
        fields,
        expected_error,
    ):
        with expected_error:
            extractor = extractor_class()

            intro_protocol = getattr(self, intro_func)(fields)
            extractor.input(intro_protocol)
            assert extractor.is_active()
            result = await extractor.output()
            assert isinstance(result, ExtractedEmailProtocol)
