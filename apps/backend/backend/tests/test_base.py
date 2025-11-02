"""
backend.tests.test_base
"""

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from pydantic import ValidationError

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.main import settings
from backend.apps.base.extractors.protocols import (
    ExtractedPaginationProtocol,
    ExtractedLocaleProtocol,
)
from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination,
    ExtractedPagination_,
)
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedPagination:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context = {}
        pagination = {
            'page': 1 if test_case != 'default_page_number' else None,
            'size': 10 if test_case != 'default_page_size' else None,
        }

        if test_case in (
            'valid_request_with_pagination',
            'default_page_number',
            'default_page_size',
        ):
            req['pagination'] = pagination
        elif test_case == 'valid_request_with_pagination_in_context':
            context['pagination'] = pagination

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @staticmethod
    def _get_intro_protocol(test_case):
        def _json():
            return (
                {
                    'pagination': pagination,
                }
                if test_case
                in (
                    'valid_request_with_pagination',
                    'default_page_number',
                    'default_page_size',
                )
                else {}
            )

        req = make_mocked_request('POST', '/')
        pagination = {
            'page': 1 if test_case != 'default_page_number' else None,
            'size': 10 if test_case != 'default_page_size' else None,
        }

        req.json = make_mocked_coro(_json())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_request_with_pagination',
            'valid_request_with_pagination_in_context',
            'request_without_pagination',
            'request_with_pagination_disabled',
            'default_page_number',
            'default_page_size',
        ],
    )
    async def test_extracted_pagination(self, test_case):
        is_pagination_enabled = test_case != 'request_with_pagination_disabled'

        extractor = ExtractedPagination(is_enabled=is_pagination_enabled)

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedPaginationProtocol)
        assert result.pagination.page
        assert result.pagination.size

        if test_case in (
            'request_without_pagination',
            'request_with_pagination_disabled',
            'default_page_size',
        ):
            assert (
                result.pagination.size == settings.PAGINATION_DEFAULT_PAGE_SIZE
            )
        elif test_case == 'default_page_number':
            assert result.pagination.page == 1

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_request_with_pagination',
            'request_without_pagination',
            'request_with_pagination_disabled',
            'default_page_number',
            'default_page_size',
        ],
    )
    async def test_extracted_pagination_(self, test_case):
        is_pagination_enabled = test_case != 'request_with_pagination_disabled'

        extractor = ExtractedPagination_(is_enabled=is_pagination_enabled)

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedPaginationProtocol)
        assert result.pagination.page
        assert result.pagination.size

        if test_case in (
            'request_without_pagination',
            'request_with_pagination_disabled',
            'default_page_size',
        ):
            assert (
                result.pagination.size == settings.PAGINATION_DEFAULT_PAGE_SIZE
            )
        elif test_case == 'default_page_number':
            assert result.pagination.page == 1
            assert result.pagination.size == 10


@pytest.mark.asyncio
class TestGraphQLRequestContext:
    async def test_graphql_request_context(self):
        context = {}

        ctx = GraphQLRequestContext(context)

        # check any instance attribute can be assigned by dot
        ctx.is_valid = True
        ctx.obj = object

        # check any instance attribute can be accessed by the dot
        assert ctx.is_valid
        assert isinstance(ctx.obj, object)

        # check any instance attribute can be accessed by the key
        assert ctx['is_valid']
        assert isinstance(ctx['obj'], object)
        assert ctx.get('is_valid')
        assert isinstance(ctx.get('obj'), object)

        # check the instance attribute can be deleted by dot
        del ctx.obj
        with pytest.raises(AttributeError):
            assert ctx.obj

        # check accessing the unknown attribute by dot will raise AttributeError
        with pytest.raises(AttributeError):
            assert ctx.has_key

        # check accessing the unknown attribute by key will raise KeyError
        with pytest.raises(KeyError):
            assert ctx['has_key']

        # check accessing the unknown attribute by get method will not raise AttributeError
        assert not ctx.get('has_key')

        # check the __repr__ method returns readable instance name
        assert ctx.__repr__() == "<GraphQLRequestContext {'is_valid': True}>"

        # check the instance can behave as a classic dictionary
        ctx.update({'has_key': True})
        assert ctx['has_key']
        assert ctx.has_key


@pytest.mark.asyncio
class TestExtractedLocale:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        request_headers = {}
        if test_case in (
            'has_locale_in_headers',
            'has_wrong_locale_in_headers',
        ):
            request_headers['X-Locale'] = (
                LocaleType.EN.value
                if test_case == 'has_locale_in_headers'
                else 'UA'
            )

        req = make_mocked_request('POST', '/', headers=request_headers)
        context = GraphQLRequestContext(
            {
                'req': req,
            }
        )

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_locale_in_headers', not_raises(Exception)),
            ('has_no_locale_in_headers', not_raises(Exception)),
            ('has_wrong_locale_in_headers', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_pagination(self, test_case, expected_error):
        extractor = ExtractedLocale()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedLocaleProtocol)
            if test_case == 'has_no_locale_in_headers':
                assert result.locale == LocaleType.NL  # default value
            else:
                assert result.locale == LocaleType.EN
