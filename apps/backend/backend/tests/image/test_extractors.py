"""
backend.tests.image.test_extractors
"""

import base64

import pytest
from aiohttp.multipart import CIMultiDict
from aiohttp.multipart import CIMultiDictProxy
from aiohttp.test_utils import make_mocked_coro, make_mocked_request
from aiohttp.web_request import FileField
from pydantic import ValidationError

from backend.apps.base.protocols import (
    IntroProtocol,
    GraphIntroProtocol,
)
from backend.apps.image.extractors.extracted_image_id import (
    ExtractedImageId_,
    ExtractedImageId,
)
from backend.apps.image.extractors.extracted_images_to_update_ids import (
    ExtractedImagesToUpdateIds,
)
from backend.apps.image.types import ImageEntityTypes
from backend.apps.image.extractors.extracted_image import (
    ExtractedFeedbackImage,
)
from backend.apps.image.extractors.extracted_image_ import ExtractedImage_
from backend.apps.image.extractors.extracted_image_fields import (
    ExtractedImageFields,
    ExtractedFeedbackImageType,
)
from backend.apps.image.extractors.extracted_images_ids import (
    ExtractedImagesIds,
)
from backend.apps.image.extractors.protocols import (
    ExtractedImageIdProtocol,
    ExtractedImagesToUpdateIdsProtocol,
)
from backend.apps.image.extractors.protocols import (
    ExtractedImageFieldsProtocol,
)
from backend.apps.image.extractors.protocols import ExtractedImageProtocol
from backend.apps.image.extractors.protocols import ExtractedImagesIdsProtocol
from backend.apps.image.extractors.extracted_images_ids_ import (
    ExtractedImagesIds_,
)
from backend.tests.conftest import not_raises
from backend.tests.image.test_stores import generate_image
from backend.utils.exceptions import (
    NotFoundError,
)
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedImage_:
    @staticmethod
    def _get_intro_protocol_with_image(is_empty=False):
        image = generate_image('png')

        multipart_form_data = {
            'image': FileField(
                name='Test image',
                filename=image.name,
                file=image,
                content_type='multipart/form-data',
                headers=CIMultiDictProxy(CIMultiDict()),
            ),
            'label_id': 1,
        }
        if is_empty:
            multipart_form_data = {}

        def post_():
            return multipart_form_data

        req = make_mocked_request('POST', '/')
        req.post = make_mocked_coro(post_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'is_empty,expected_error',
        [
            # Image file is in request multipart data
            (False, not_raises(NotFoundError)),
            # Image file is not in request multipart data
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_extracted_image(self, expected_error, is_empty):
        extractor = ExtractedImage_()

        intro_protocol = self._get_intro_protocol_with_image(is_empty)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedImageProtocol)
            assert result.image
            assert result.image_filename


@pytest.mark.asyncio
class TestExtractedFeedbackImage:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        image_file = generate_image('png')  # image file
        img_str = base64.b64encode(image_file.read()).decode('utf-8')
        # Generate the data URI string
        image_str = f'data:image/png;base64,{img_str}'

        req = make_mocked_request('POST', '/')
        req['avatar_image'] = image_str
        req['user_name'] = 'Test User'

        if test_case == 'invalid_feedback_avatar_image':
            req['avatar_image'] = 'data:image/png;base64,invalid_image'

        if test_case == 'no_image':
            req.pop('avatar_image')

        if test_case == 'avatar_is_not_changed':
            req['is_avatar_changed'] = False

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_feedback_avatar_image', not_raises(Exception)),
            ('invalid_feedback_avatar_image', pytest.raises(JsonBadRequest)),
            ('no_image', not_raises(Exception)),
            ('avatar_is_not_changed', not_raises(Exception)),
        ],
    )
    async def test_extracted_feedback_image(self, test_case, expected_error):
        extractor = ExtractedFeedbackImage()

        intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedImageProtocol)
            assert bool(result.image) == (
                test_case == 'valid_feedback_avatar_image'
            )


@pytest.mark.asyncio
class TestExtractedImageFields:
    @staticmethod
    def _get_post_intro_protocol(invalid_fields=False):
        body = {
            'entity_id': 1,
            'entity_type': 'UNKNOWN'
            if invalid_fields
            else ImageEntityTypes.SPACE.value,
        }

        def json_():
            return body

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'is_fake,expected_error',
        [
            # Valid fields
            (False, not_raises(ValidationError)),
            # Invalid fields
            (True, pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_image_fields(self, is_fake, expected_error):
        extractor = ExtractedImageFields()

        intro_protocol = self._get_post_intro_protocol(is_fake)
        extractor.input(intro_protocol)

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedImageFieldsProtocol)
            assert result.image_fields


@pytest.mark.asyncio
class TestExtractedFeedbackImageType:
    async def test_extracted_feedback_image_type(self):
        extractor = ExtractedFeedbackImageType()

        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedImageFieldsProtocol)
        assert result.image_fields.entity_type == ImageEntityTypes.FEEDBACK


@pytest.mark.asyncio
class TestExtractedImageId_:
    @staticmethod
    def _get_intro_protocol(is_fake=False):
        req = make_mocked_request(
            'GET', '/', match_info={'image_id': None if is_fake else 1}
        )
        return IntroProtocol(request=req)

    @staticmethod
    def _post_intro_protocol(is_fake=False):
        body = {'image_id': None if is_fake else 1}

        def json_():
            return body

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'is_fake,protocol',
        [
            # Valid ID in GET
            (False, '_get_intro_protocol'),
            # Valid ID in POST
            (False, '_post_intro_protocol'),
            # None in POST
            (True, '_post_intro_protocol'),
        ],
    )
    async def test_extracted_image_id(self, is_fake, protocol):
        extractor = ExtractedImageId_()

        intro_protocol = getattr(self, protocol)(is_fake)
        extractor.input(intro_protocol)

        result = await extractor.output()
        assert isinstance(result, ExtractedImageIdProtocol)
        assert bool(result.image_id) != is_fake


@pytest.mark.asyncio
class TestExtractedImagesIds_:
    @staticmethod
    def _get_images_post_intro_protocol(is_fake=False):
        body = {} if is_fake else {'images_ids': [1, 2]}

        def json_():
            return body

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @staticmethod
    def _get_images_get_intro_protocol(is_fake=False):
        req = make_mocked_request(
            'GET', '/', match_info={'images_ids': [1, 2]}
        )
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'extractor_class,intro_method,is_fake,expected_error',
        [
            # ExtractedImagesIds_ with valid protocol
            (
                ExtractedImagesIds_,
                '_get_images_post_intro_protocol',
                False,
                not_raises(JsonBadRequest),
            ),
            # ExtractedImagesIds_ with valid protocol - empty result
            (
                ExtractedImagesIds_,
                '_get_images_post_intro_protocol',
                True,
                not_raises(JsonBadRequest),
            ),
            # ExtractedImagesIds_ with invalid protocol
            (
                ExtractedImagesIds_,
                '_get_images_get_intro_protocol',
                False,
                pytest.raises(JsonBadRequest),
            ),
        ],
    )
    async def test_extracted_images_ids(
        self, extractor_class, intro_method, is_fake, expected_error
    ):
        extractor = extractor_class()

        intro_protocol = getattr(self, intro_method)(is_fake)
        extractor.input(intro_protocol)

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedImagesIdsProtocol)
            assert bool(result.images_ids) != is_fake


@pytest.mark.asyncio
class TestExtractedImagesIds:
    @staticmethod
    def _get_images_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        if test_case == 'can_extract_image_ids_from_request':
            req['images_ids'] = [1, 2]
        elif test_case == 'can_extract_image_ids_from_request_input':
            req['input'] = {'images_ids': [1, 2]}
        elif test_case == 'can_extract_single_image_id_from_request':
            req['image_id'] = 1
        elif test_case == 'can_extract_single_image_id_from_request_input':
            req['input'] = {'image_id': 1}
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'can_extract_image_ids_from_request',
            'can_extract_image_ids_from_request_input',
            'can_extract_single_image_id_from_request',
            'can_extract_single_image_id_from_request_input',
        ],
    )
    async def test_extracted_images_ids(
        self,
        test_case,
    ):
        extractor = ExtractedImagesIds()

        intro_protocol = self._get_images_graph_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedImagesIdsProtocol)
        assert bool(result.images_ids) == (
            test_case
            in (
                'can_extract_image_ids_from_request',
                'can_extract_image_ids_from_request_input',
                'can_extract_single_image_id_from_request',
                'can_extract_single_image_id_from_request_input',
            )
        )


@pytest.mark.asyncio
class TestExtractedImagesToUpdateIds:
    @staticmethod
    def _get_images_post_intro_protocol(
        images_to_delete_ids_value, images_ids_value
    ):
        body = {
            'images_to_delete_ids': images_to_delete_ids_value,
            'images_ids': images_ids_value,
        }

        def json_():
            return body

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'intro_method,images_to_delete_ids_value,images_ids_value,expected_error',
        [
            # ExtractedImagesToDeleteIds with valid protocol
            (
                '_get_images_post_intro_protocol',
                [1, 2],
                [3, 4],
                not_raises(Exception),
            ),
            # ExtractedImagesToDeleteIds with invalid data type
            (
                '_get_images_post_intro_protocol',
                [1, 2],
                [1],
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_images_to_delete_ids(
        self,
        intro_method,
        images_to_delete_ids_value,
        images_ids_value,
        expected_error,
    ):
        extractor = ExtractedImagesToUpdateIds()

        intro_protocol = getattr(self, intro_method)(
            images_to_delete_ids_value, images_ids_value
        )
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedImagesToUpdateIdsProtocol)


@pytest.mark.asyncio
class TestExtractedImageId:
    @staticmethod
    def _get_graph_intro_protocol(in_request, in_context, in_input):
        req = make_mocked_request('POST', '/')
        req['input'] = {}
        context = {}

        if in_request:
            req['image_id'] = 1

        if in_context:
            context['image_id'] = 1

        if in_input:
            req['input']['image_id'] = 1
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
    async def test_extracted_image_id(self, in_request, in_context, in_input):
        extractor = ExtractedImageId()

        graph_intro_protocol = self._get_graph_intro_protocol(
            in_request, in_context, in_input
        )
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedImageIdProtocol)
        assert result.image_id
