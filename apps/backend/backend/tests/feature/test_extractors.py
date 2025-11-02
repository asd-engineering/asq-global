"""
backend.tests.feature.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_coro, make_mocked_request
from backend.apps.base.protocols import (
    IntroProtocol,
    GraphIntroProtocol,
)
from backend.apps.feature.extractors.extracted_feature_ids import (
    ExtractedFeatureIds,
)
from backend.apps.feature.extractors.extracted_feature_ids_ import (
    ExtractedFeatureIds_,
)
from backend.apps.feature.extractors.extracted_feature_ids_to_delete import (
    ExtractedFeatureIdsToDelete,
)
from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsProtocol,
)
from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsToDeleteProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.exceptions import RequestDataError
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _get_features_rest_post_intro_protocol():
        json_data = {'feature_ids': [1, 2], 'feature_ids_to_delete': [3, 4]}

        def json_():
            return json_data

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @staticmethod
    def _get_features_rest_get_intro_protocol():
        req = make_mocked_request('GET', '/')
        return IntroProtocol(request=req)

    @staticmethod
    def _get_features_graph_intro_protocol():
        req = make_mocked_request('POST', '/')
        req['feature_ids'] = [1, 2]
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'extractor_class,intro_func,expected_error',
        [
            (
                ExtractedFeatureIds_,
                '_get_features_rest_post_intro_protocol',
                not_raises(RequestDataError),
            ),
            (
                ExtractedFeatureIds_,
                '_get_features_rest_get_intro_protocol',
                pytest.raises(RequestDataError),
            ),
            (
                ExtractedFeatureIds,
                '_get_features_graph_intro_protocol',
                not_raises(RequestDataError),
            ),
        ],
    )
    async def test_extracted_feature_ids(
        self, extractor_class, intro_func, expected_error
    ):
        with expected_error:
            extractor = extractor_class()

            intro_protocol = getattr(self, intro_func)()
            extractor.input(intro_protocol)
            assert extractor.is_active()

            result = await extractor.output()
            assert isinstance(result, ExtractedFeatureIdsProtocol)
            assert hasattr(result, 'feature_ids')
            assert result.feature_ids

    @pytest.mark.parametrize(
        'intro_func,expected_error',
        [
            (
                '_get_features_rest_post_intro_protocol',
                not_raises(JsonBadRequest),
            ),
            (
                '_get_features_rest_get_intro_protocol',
                pytest.raises(JsonBadRequest),
            ),
        ],
    )
    async def test_extracted_feature_ids_to_delete(
        self, intro_func, expected_error
    ):
        with expected_error:
            extractor = ExtractedFeatureIdsToDelete()

            intro_protocol = getattr(self, intro_func)()
            extractor.input(intro_protocol)
            assert extractor.is_active()

            result = await extractor.output()
            assert isinstance(result, ExtractedFeatureIdsToDeleteProtocol)
            assert hasattr(result, 'feature_ids_to_delete')
            assert result.feature_ids_to_delete
