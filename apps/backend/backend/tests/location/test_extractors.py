"""
backend.tests.location.test_extractors
"""

from typing import Any, Dict

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.location.extractors.extracted_city_seo_details import (
    ExtractedCitySeoDetails,
)
from backend.apps.location.extractors.extracted_location_id import (
    ExtractedLocationId,
)
from backend.apps.location.extractors.extracted_seo_entity_type import (
    ExtractedSeoEntityType,
)
from backend.apps.location.extractors.extracted_slug import (
    ExtractedSeoEntitySlug,
)
from backend.apps.location.extractors.protocols import (
    ExtractedSeoEntityTypeProtocol,
    ExtractedSeoEntitySlugProtocol,
    ExtractedCitySeoProtocol,
    ExtractedLocationIdProtocol,
)
from backend.apps.location.types import LocationType
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedSeoEntityType:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context: Dict[str, Any] = {}
        entity_type = LocationType.CITY.value

        req['entity_type'] = entity_type

        if test_case == 'type_in_request_context':
            req.pop('entity_type')
            context['entity_type'] = entity_type
        elif test_case in ('type_in_input', 'show_all_entities'):
            req.pop('entity_type')
            req['input'] = {'entity_type': entity_type}
            if test_case == 'show_all_entities':
                req['input']['show_all'] = True
        elif test_case == 'invalid_type':
            req['entity_type'] = 'COUNTRY'
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('type_in_request', not_raises(Exception)),
            ('type_in_request_context', not_raises(Exception)),
            ('type_in_input', not_raises(Exception)),
            ('invalid_type', pytest.raises(ValidationError)),
            ('show_all_entities', not_raises(Exception)),
        ],
    )
    async def test_extracted_seo_entity_type(self, test_case, expected_error):
        extractor = ExtractedSeoEntityType()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedSeoEntityTypeProtocol)
            assert result.seo_entity_type
            if test_case == 'show_all_entities':
                assert result.show_all


@pytest.mark.asyncio
class TestExtractedSeoEntitySlug:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context: Dict[str, Any] = {}
        slug = '/noord-holland/amsterdam'

        req['slug'] = slug

        if test_case == 'slug_in_request_context':
            req.pop('slug')
            context['slug'] = slug
        elif test_case == 'slug_in_input':
            req.pop('slug')
            req['input'] = {'slug': slug}
        elif test_case == 'invalid_slug_not_enough_depth':
            req['slug'] = '/'
        elif test_case == 'slug_in_request_only_region':
            req['slug'] = '/noord-holland'
        elif test_case == 'slug_in_parent_object':
            req['slug'] = None
            req['seo_entity_slug'] = slug
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('slug_in_request', not_raises(Exception)),
            ('slug_in_request_only_region', not_raises(Exception)),
            ('slug_in_request_context', not_raises(Exception)),
            ('slug_in_input', not_raises(Exception)),
            ('slug_in_parent_object', not_raises(Exception)),
            ('invalid_slug_not_enough_depth', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_seo_entity_slug(self, test_case, expected_error):
        extractor = ExtractedSeoEntitySlug()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedSeoEntitySlugProtocol)
            assert result.slug
            assert result.region_slug == 'noord-holland'
            assert result.city_slug == (
                'amsterdam'
                if test_case != 'slug_in_request_only_region'
                else None
            )


@pytest.mark.asyncio
class TestExtractedCitySeoDetails:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req_input = {
            'city_id': 1,
            'h2': '1',
            'h1': '2',
            'description': None,
        }
        req['input'] = req_input

        if test_case == 'city_id_is_missing':
            req_input.pop('city_id')
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('city_id_is_missing', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_city_seo_details(self, test_case, expected_error):
        extractor = ExtractedCitySeoDetails()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedCitySeoProtocol)
            assert result.seo


@pytest.mark.asyncio
class TestExtractedLocationId:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context: Dict[str, Any] = {}
        location_id = 1

        req['seo_entity_id'] = location_id

        if test_case == 'id_in_request_context':
            req.pop('seo_entity_id')
            context['seo_entity_id'] = location_id
        elif test_case == 'id_in_input':
            req.pop('seo_entity_id')
            req['input'] = {'seo_entity_id': location_id}
        elif test_case == 'no_id':
            req.pop('seo_entity_id')
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('id_in_request', not_raises(Exception)),
            ('id_in_request_context', not_raises(Exception)),
            ('id_in_input', not_raises(Exception)),
            ('no_id', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_location_id(self, test_case, expected_error):
        extractor = ExtractedLocationId()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedLocationIdProtocol)
            assert result.location_id
