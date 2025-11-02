"""
backend.tests.organisation.test_extractors
"""

import enum

import pytest
from aiohttp.test_utils import make_mocked_coro, make_mocked_request

from backend.apps.base.protocols import IntroProtocol, GraphIntroProtocol
from backend.apps.organisation.extractors.extracted_organisation_fields import (
    ExtractedOrganisationFields,
)
from backend.apps.organisation.extractors.extracted_organisation_id import (
    ExtractedOrganisationId,
    ExtractedOrganisationId_,
)
from backend.apps.organisation.extractors.protocols import (
    ExtractedOrganisationFieldsProtocol,
    ExtractedOrganisationIdProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import (
    ProcessingError,
    JsonBadRequest,
    RequestDataError,
)
from backend.utils.graphql_request_context import GraphQLRequestContext


PUBLIC_ORG_JSON = {
    'organisation_name': 'The Gradient',
    'coc': '53012321',
    'vat_number': 'NL123456789B01',
    'vat_rate': 21,
    'is_finance_coc_geo': False,
    'finance_email': 'org@asq.global',
    'finance_place_id': 'ChIJNXLjHWquEmsRF4532QvpIlY',
}


class ExtractedOrganisationFieldsTestCase(enum.Enum):
    PUBLIC_ORGANISATION = enum.auto()
    PRIVATE_ORGANISATION = enum.auto()
    NO_PUBLIC_FLAG_IN_FLOW = enum.auto()
    GET_REQUEST_INSTEAD_OF_POST = enum.auto()
    PUBLIC_WITH_MISSING_FIELDS = enum.auto()
    PRIVATE_WITH_MISSING_FIELDS = enum.auto()
    VAT_NUMBER_LENGTH = enum.auto()
    INCORRECT_VAT_NUMBER_FIRST_LETTERS = enum.auto()
    INCORRECT_VAT_NUMBER_NOT_ENOUGH_DIGITS = enum.auto()
    INCORRECT_VAT_NUMBER_NO_B_LETTER = enum.auto()
    INCORRECT_VAT_NUMBER_WRONG_SUFFIX = enum.auto()


@pytest.mark.asyncio
class TestExtractedOrganisationFields:
    @staticmethod
    def _get_intro_protocol(test_case):
        def _post():
            organisation = PUBLIC_ORG_JSON.copy()
            if (
                test_case
                == ExtractedOrganisationFieldsTestCase.PRIVATE_ORGANISATION
            ):
                organisation.pop('organisation_name')
                organisation.pop('coc')
                organisation['place_id'] = 'ChIJNXLjHWquEmsRF4532QvpIlY'
            elif (
                test_case
                == ExtractedOrganisationFieldsTestCase.PUBLIC_WITH_MISSING_FIELDS
            ):
                organisation.pop('organisation_name')
            elif (
                test_case
                == ExtractedOrganisationFieldsTestCase.VAT_NUMBER_LENGTH
            ):
                organisation['vat_number'] = 'NL 123456789 B01'
            elif (
                test_case
                == ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_FIRST_LETTERS
            ):
                organisation['vat_number'] = 'UK123456789B01'
            elif (
                test_case
                == ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_NOT_ENOUGH_DIGITS
            ):
                organisation['vat_number'] = 'NL12345678B01'
            elif (
                test_case
                == ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_NO_B_LETTER
            ):
                organisation['vat_number'] = 'NL123456789C01'
            elif (
                test_case
                == ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_WRONG_SUFFIX
            ):
                organisation['vat_number'] = 'NL123456789B00'
            return organisation

        req = make_mocked_request('POST', '/')

        if (
            test_case
            != ExtractedOrganisationFieldsTestCase.GET_REQUEST_INSTEAD_OF_POST
        ):
            req.json = make_mocked_coro(_post())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                ExtractedOrganisationFieldsTestCase.PUBLIC_ORGANISATION,
                not_raises(Exception),
            ),
            (
                ExtractedOrganisationFieldsTestCase.PRIVATE_ORGANISATION,
                not_raises(Exception),
            ),
            (
                ExtractedOrganisationFieldsTestCase.NO_PUBLIC_FLAG_IN_FLOW,
                pytest.raises(ProcessingError),
            ),
            (
                ExtractedOrganisationFieldsTestCase.GET_REQUEST_INSTEAD_OF_POST,
                pytest.raises(JsonBadRequest),
            ),
            (
                ExtractedOrganisationFieldsTestCase.PUBLIC_WITH_MISSING_FIELDS,
                pytest.raises(RequestDataError),
            ),
            (
                ExtractedOrganisationFieldsTestCase.PRIVATE_WITH_MISSING_FIELDS,
                pytest.raises(RequestDataError),
            ),
            (
                ExtractedOrganisationFieldsTestCase.VAT_NUMBER_LENGTH,
                pytest.raises(RequestDataError),
            ),
            (
                ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_FIRST_LETTERS,
                pytest.raises(RequestDataError),
            ),
            (
                ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_NOT_ENOUGH_DIGITS,
                pytest.raises(RequestDataError),
            ),
            (
                ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_NO_B_LETTER,
                pytest.raises(RequestDataError),
            ),
            (
                ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_WRONG_SUFFIX,
                pytest.raises(RequestDataError),
            ),
        ],
    )
    async def test_extracted_organisation_fields(
        self, test_case, expected_error
    ):
        is_public = None
        if test_case in (
            ExtractedOrganisationFieldsTestCase.PUBLIC_ORGANISATION,
            ExtractedOrganisationFieldsTestCase.GET_REQUEST_INSTEAD_OF_POST,
            ExtractedOrganisationFieldsTestCase.PUBLIC_WITH_MISSING_FIELDS,
            ExtractedOrganisationFieldsTestCase.VAT_NUMBER_LENGTH,
            ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_FIRST_LETTERS,
            ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_NOT_ENOUGH_DIGITS,
            ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_NO_B_LETTER,
            ExtractedOrganisationFieldsTestCase.INCORRECT_VAT_NUMBER_WRONG_SUFFIX,
        ):
            is_public = True
        elif test_case in (
            ExtractedOrganisationFieldsTestCase.PRIVATE_ORGANISATION,
            ExtractedOrganisationFieldsTestCase.PRIVATE_WITH_MISSING_FIELDS,
        ):
            is_public = False

        extractor = ExtractedOrganisationFields(is_public=is_public)

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedOrganisationFieldsProtocol)
            assert result.organisation_fields


@pytest.mark.asyncio
class TestExtractedOrganisationId_:
    @staticmethod
    def _get_intro_protocol(test_case):
        def _post():
            return {'organisation_id': 1}

        req = make_mocked_request('POST', '/')

        if test_case == 'id_in_request_body':
            req.json = make_mocked_coro(_post())
        elif test_case == 'id_in_query_string':
            req = make_mocked_request(
                'GET', '/', match_info={'organisation_id': 1}
            )
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case',
        [
            'id_in_query_string',
            'id_in_request_body',
            'id_not_provided',
        ],
    )
    async def test_extracted_organisation_id_(self, test_case):
        extractor = ExtractedOrganisationId_()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedOrganisationIdProtocol)
        assert bool(result.organisation_id) == (test_case != 'id_not_provided')


@pytest.mark.asyncio
class TestExtractedOrganisationId:
    @staticmethod
    def _get_intro_protocol(in_request, in_context, in_input):
        req = make_mocked_request('POST', '/')
        req['input'] = {}
        context = {}

        if in_request:
            req['organisation_id'] = 1

        if in_context:
            context['organisation_id'] = 1

        if in_input:
            req['input']['organisation_id'] = 1
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'in_request,in_context,in_input',
        [
            (True, False, False),
            (False, True, False),
            (False, False, True),
        ],
    )
    async def test_extracted_organisation_id(
        self, in_request, in_context, in_input
    ):
        extractor = ExtractedOrganisationId()

        intro_protocol = self._get_intro_protocol(
            in_request, in_context, in_input
        )
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedOrganisationIdProtocol)
        assert hasattr(result, 'organisation_id')
        assert result.organisation_id
