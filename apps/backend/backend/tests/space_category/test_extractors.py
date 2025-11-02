"""
backend.tests.space_category.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro

from backend.apps.base.protocols import (
    GraphIntroProtocol,
    IntroProtocol,
)
from backend.apps.space_category.extractors.extracted_space_categories_fields import (
    ExtractedSpaceCategoriesFields,
)
from backend.apps.space_category.extractors.protocols import (
    ExtractedSpaceCategoriesFieldsProtocol,
)
from backend.apps.space_category.extractors.extracted_space_categories_fields import (
    ExtractedSpaceCategoriesFields_,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


SPACE_CATEGORIES_INPUT = [
    {'category_id': 1, 'has_mandatory': True},
    {'category_id': 2, 'has_mandatory': False},
]


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _get_space_categories_graph_intro_protocol():
        req = make_mocked_request('POST', '/')
        req['objects'] = SPACE_CATEGORIES_INPUT
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @staticmethod
    def _get_space_categories_graph_empty_intro_protocol():
        req = make_mocked_request('POST', '/')
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @staticmethod
    def _get_space_categories_post_rest_intro_protocol():
        def json_():
            fields = SPACE_CATEGORIES_INPUT.copy()
            return {'categories': fields}

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @staticmethod
    def _get_space_categories_get_rest_intro_protocol():
        req = make_mocked_request('GET', '/')
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'extractor_class,protocol_func,expected_error,expected_bool',
        [
            (
                ExtractedSpaceCategoriesFields_,
                '_get_space_categories_post_rest_intro_protocol',
                not_raises(JsonBadRequest),
                True,
            ),
            # Wrong request method
            (
                ExtractedSpaceCategoriesFields_,
                '_get_space_categories_get_rest_intro_protocol',
                pytest.raises(JsonBadRequest),
                True,
            ),
            (
                ExtractedSpaceCategoriesFields,
                '_get_space_categories_graph_intro_protocol',
                not_raises(JsonBadRequest),
                True,
            ),
            # Empty request
            (
                ExtractedSpaceCategoriesFields,
                '_get_space_categories_graph_empty_intro_protocol',
                not_raises(JsonBadRequest),
                False,
            ),
        ],
    )
    async def test_extracted_space_categories_fields(
        self, extractor_class, protocol_func, expected_error, expected_bool
    ):
        extracted = extractor_class()

        intro_protocol = getattr(self, protocol_func)()
        extracted.input(intro_protocol)
        assert extracted.is_active()

        with expected_error:
            result = await extracted.output()
            assert isinstance(result, ExtractedSpaceCategoriesFieldsProtocol)
            assert hasattr(result, 'space_category_fields')
            assert isinstance(result.space_category_fields, list)
            assert bool(result.space_category_fields) == expected_bool
