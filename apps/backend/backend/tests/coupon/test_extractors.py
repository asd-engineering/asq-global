"""
backend.tests.coupon.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from datetime import datetime
from pydantic import ValidationError

from backend.apps.base.protocols import (
    GraphIntroProtocol,
    IntroProtocol,
)
from backend.apps.coupon.extractors.extracted_coupon_code import (
    ExtractedCouponCode,
)
from backend.apps.coupon.extractors.extracted_coupon_fields import (
    ExtractedCouponCreationFields,
    ExtractedCouponEditFields,
)
from backend.apps.coupon.extractors.extracted_coupon_id import (
    ExtractedCouponId,
    ExtractedCouponId_,
)
from backend.apps.coupon.extractors.protocols import (
    ExtractedCouponCodeProtocol,
    ExtractedCouponIdProtocol,
    ExtractedCouponCreationFieldsProtocol,
    ExtractedCouponEditFieldsProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedCouponCode:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context = {}

        if test_case == 'id_in_request':
            req['code'] = 'code'
        elif test_case == 'id_in_context':
            context['code'] = 'code'
        elif test_case == 'code_too_long':
            req['code'] = 'c' * 100
        else:
            req['input'] = {'code': 'code'}
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('id_in_request', not_raises(Exception)),
            ('id_in_context', not_raises(Exception)),
            ('id_in_input', not_raises(Exception)),
            ('code_too_long', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_coupon_code(self, test_case, expected_error):
        extractor = ExtractedCouponCode()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedCouponCodeProtocol)
            assert result.coupon_code


@pytest.mark.asyncio
class TestExtractedCouponId:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['input'] = {}
        context = {}

        if test_case == 'id_in_request':
            req['coupon_id'] = 1
        elif test_case == 'id_in_context':
            context['coupon_id'] = 1
        else:
            req['input']['coupon_id'] = 1

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'id_in_request',
            'id_in_context',
            'id_in_input',
        ],
    )
    async def test_extracted_coupon_id(self, test_case):
        extractor = ExtractedCouponId()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedCouponIdProtocol)
        assert result.coupon_id


@pytest.mark.asyncio
class TestExtractedCouponId_:
    @staticmethod
    def _get_intro_protocol(test_case):
        def json_():
            fields = {'coupon_id': 1}

            if test_case == 'post_method_id_in_input':
                fields = {
                    'input': {
                        'coupon_id': 1,
                    }
                }
            return fields

        if test_case == 'get_method':
            req = make_mocked_request('GET', '/', match_info={'coupon_id': 1})
        else:
            req = make_mocked_request('POST', '/')

            if test_case != 'post_method_but_no_fields':
                req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('post_method_id_in_body', not_raises(Exception)),
            ('post_method_id_in_input', not_raises(Exception)),
            ('get_method', pytest.raises(JsonBadRequest)),
            ('post_method_but_no_fields', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_coupon_id_(self, test_case, expected_error):
        extractor = ExtractedCouponId_()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedCouponIdProtocol)
            assert result.coupon_id


@pytest.mark.asyncio
class TestExtractedCouponCreationFields:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['input'] = {
            'coupon_code': 'test',
            'starts_from': f'{datetime.now():%Y-%m-%d %H:%M}',
            'expires_at': f'{datetime.now():%Y-%m-%d %H:%M}',
            'discount_percentage': 10,
            'usage_limit': None,
            'is_active': True,
            'is_multi_use': False,
        }

        if test_case == 'coupon_code_injection':
            req['input']['coupon_code'] = '<script>alert("test")</script>'
        elif test_case == 'coupon_code_invalid':
            req['input']['coupon_code'] = 'c' * 100
        elif test_case == 'coupon_description_injection':
            req['input'][
                'coupon_description'
            ] = '<script>alert("test")</script>'
        elif test_case == 'coupon_description_invalid':
            req['input']['coupon_description'] = 'c' * 1000
        elif test_case == 'discount_percentage_invalid':
            req['input']['discount_percentage'] = 101
        elif test_case == 'usage_limit_invalid':
            req['input']['usage_limit'] = 1000
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('all_valid', not_raises(Exception)),
            ('coupon_code_injection', pytest.raises(JsonBadRequest)),
            ('coupon_code_invalid', pytest.raises(ValidationError)),
            ('coupon_description_injection', pytest.raises(JsonBadRequest)),
            ('coupon_description_invalid', pytest.raises(ValidationError)),
            ('discount_percentage_invalid', pytest.raises(ValidationError)),
            ('usage_limit_invalid', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_coupon_creation_fields(
        self, test_case, expected_error
    ):
        extractor = ExtractedCouponCreationFields()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedCouponCreationFieldsProtocol)
            assert result.coupon_fields
            print(result.coupon_fields)
            assert result.coupon_fields.usage_limit == 1


@pytest.mark.asyncio
class TestExtractedCouponEditFields:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['input'] = {
            'coupon_code': 'test',
            'coupon_description': None,
            'starts_from': f'{datetime.now():%Y-%m-%d %H:%M}',
            'expires_at': f'{datetime.now():%Y-%m-%d %H:%M}',
            'discount_percentage': 10,
            'usage_limit': 1,
            'is_active': True,
            'is_multi_use': False,
        }

        if test_case == 'coupon_code_injection':
            req['input']['coupon_code'] = '<script>alert("test")</script>'
        elif test_case == 'coupon_code_invalid':
            req['input']['coupon_code'] = 'c' * 100
        elif test_case == 'coupon_description_injection':
            req['input'][
                'coupon_description'
            ] = '<script>alert("test")</script>'
        elif test_case == 'coupon_description_invalid':
            req['input']['coupon_description'] = 'c' * 1000
        elif test_case == 'discount_percentage_invalid':
            req['input']['discount_percentage'] = 101
        elif test_case == 'usage_limit_invalid':
            req['input']['usage_limit'] = 1000
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('all_valid', not_raises(Exception)),
            ('coupon_code_injection', pytest.raises(JsonBadRequest)),
            ('coupon_code_invalid', pytest.raises(JsonBadRequest)),
            ('coupon_description_injection', pytest.raises(JsonBadRequest)),
            ('coupon_description_invalid', pytest.raises(JsonBadRequest)),
            ('discount_percentage_invalid', pytest.raises(JsonBadRequest)),
            ('usage_limit_invalid', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_coupon_edit_fields(
        self, test_case, expected_error
    ):
        extractor = ExtractedCouponEditFields()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedCouponEditFieldsProtocol)
            assert result.coupon_fields
