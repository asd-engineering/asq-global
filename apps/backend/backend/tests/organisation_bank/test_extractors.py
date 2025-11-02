"""
backend.tests.organisation_bank.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.organisation_bank.extractors.extracted_organisation_bank_fields import (
    ExtractedOrganisationBankFields,
)
from backend.apps.organisation_bank.extractors.protocols import (
    ExtractedOrganisationBankFieldsProtocol,
)
from backend.tests.conftest import not_raises
from backend.tests.organisation_bank import (
    IBAN,
    BANK_ASCRIPTION,
    INVALID_IBAN,
    IBAN_WITH_LEADING_ZERO,
)
from backend.utils.exceptions import RequestDataError
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['bank_ascription'] = BANK_ASCRIPTION
        req['iban'] = IBAN

        if test_case == 'iban_in_lowercase':
            req['iban'] = IBAN.lower()
        elif test_case == 'iban_is_missing':
            req.pop('iban')
        elif test_case == 'bank_ascription_is_missing':
            req.pop('bank_ascription')

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'valid_iban',
                not_raises(Exception),
            ),
            (
                'iban_in_lowercase',
                not_raises(Exception),
            ),
            (
                'iban_is_missing',
                pytest.raises(RequestDataError),
            ),
            (
                'bank_ascription_is_missing',
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_organisation_bank_fields(
        self,
        test_case,
        expected_error,
    ):
        extractor = ExtractedOrganisationBankFields()

        intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedOrganisationBankFieldsProtocol)
            assert result.bank_ascription == BANK_ASCRIPTION
            assert result.iban == IBAN


@pytest.mark.asyncio
class TestExtractedOrganisationBankFields:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        iban_test_case_map = {
            'dummy_valid_iban': IBAN,
            'valid_iban_with_leading_zero': IBAN_WITH_LEADING_ZERO,
            'valid_iban_in_lowercase': IBAN.lower(),
            'invalid_iban': INVALID_IBAN,
        }

        req['bank_ascription'] = BANK_ASCRIPTION
        req['iban'] = iban_test_case_map.get(test_case)
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('dummy_valid_iban', not_raises(Exception)),
            ('valid_iban_with_leading_zero', not_raises(Exception)),
            ('valid_iban_in_lowercase', not_raises(Exception)),
            ('invalid_iban', pytest.raises(RequestDataError)),
        ],
    )
    async def test_extracted_organisation_bank_fields(
        self, test_case, expected_error
    ):
        extractor = ExtractedOrganisationBankFields()

        graph_intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedOrganisationBankFieldsProtocol)

            assert result.bank_ascription
            assert result.iban
