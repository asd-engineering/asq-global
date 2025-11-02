"""
backend.tests.image.test_stores
"""

import enum
import io

import pytest
from aiohttp.test_utils import make_mocked_coro, make_mocked_request
from pydantic import ValidationError

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.base.protocols import IntroProtocol
from backend.apps.chat.stores.protocols import UpdatedChatAvatarProtocol
from backend.apps.chat.stores.updated_chat_avatar import UpdatedChatAvatar
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionIdProtocol,
)
from backend.apps.collection.models import CollectionModel
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.feedback.models import FeedbackModel
from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.apps.image.extractors.extracted_images_to_delete_ids import (
    ExtractedImagesToDeleteIds,
)
from backend.apps.image.extractors.protocols import (
    ExtractedImagesToDeleteIdsProtocol,
    ExtractedImageProtocol,
    ExtractedImageFieldsProtocol,
    ExtractedImageIdProtocol,
    ExtractedImagesIdsProtocol,
    ExtractedImagesToUpdateIdsProtocol,
)
from backend.apps.image.models import ImageModel
from backend.apps.image.stores.all_images import AllImages
from backend.apps.image.stores.all_storage_images import AllStorageImages
from backend.apps.image.stores.bulk_deleted_all_images import (
    BulkDeletedAllImages,
)
from backend.apps.image.stores.bulk_deleted_entity_images import (
    BulkDeletedEntityImages,
)
from backend.apps.image.stores.bulk_linked_images import (
    ConnectedUploadedImages,
    BulkLinkedImages,
)
from backend.apps.image.stores.bulk_linked_space_images import (
    BulkLinkedSpaceImages,
)
from backend.apps.image.stores.created_image_record import CreatedImageRecord
from backend.apps.image.stores.deleted_storage_file import DeletedImage
from backend.apps.image.stores.protocols import (
    ImageProtocol,
    ImagesStorageServiceProtocol,
    UploadedImageProtocol,
    BulkDeletedImagesProtocol,
    StorageDeletedFilesProtocol,
    ImagesProtocol,
)
from backend.apps.image.stores.specific_image import SpecificImage
from backend.apps.image.stores.uploaded_image import UploadedImage
from backend.apps.image.types import ImageEntityTypes
from backend.apps.image.validators.models import ImageFieldsInputModel
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue.models import VenueModel
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.tests.conftest import not_raises
from backend.utils.exceptions import (
    JsonBadRequest,
    NotFoundError,
    ConflictStateError,
    RecordUpdatingError,
    RecordCreatingError,
)


IMAGE_META = {
    'id': 'JwWDMf2julJLZR/images/img_xt93kNJ5T.jpg/original',
    'url': 'https://media.asq.global/images/img_xt93kNJ5T.jpg',
    'name': 'img_xt93kNJ5T.jpg',
    'size': 59908,
    'width': 300,
    'height': 300,
    'fileId': '5ea443593329e312344412fa',
    'imagePath': '/images/img_xt93kNJ5T.jpg',
    'thumbnailUrl': (
        'https://media.asq.global/tr:n-media_library_thumbnail/'
        'images/img_xt93kNJ5T.jpg'
    ),
    'fileFolder': '/JwWDMf2julJLZR/images/img_xt93kNJ5T.jpg/',
    'transformation': '',
}


def generate_image(file_extension: str):
    """
    Generate bytes string for image example
    """

    file = None

    if file_extension.lower() == 'png':
        png_string = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\xfa\x00\x00\x00\xfa\x08\x06\x00\x00\x00\x88\xecZ='
            b'\x00\x00\x02\xefIDATx\x9c\xed\xd3A\r\xc00\x0c\xc0\xc0\xac\xfc9g(\xa6J\xf3\x1d\x02\x7f\xfc\xec\xcc\
            x0e\xf0k\xe7v\x00\xf0=\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80'
            b'\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04'
            b'\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87'
            b'\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t'
            b'\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e'
            b'\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0'
            b'\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d'
            b'\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00'
            b'\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t'
            b'\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e'
            b'\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0'
            b'\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02'
            b'\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80'
            b'\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04'
            b'\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87'
            b'\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8'
            b'\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02'
            b'\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80'
            b'\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04'
            b'\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87'
            b'\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8'
            b'\x10`t\x080:\x04\x18\x1d\x02\x8c\x0e\x01F\x87\x00\xa3C\x80\xd1!\xc0\xe8\x10`t\x080:\x04\x18\x1d\x02'
            b'\x8c\x0e\x01F\x87\x80\x17\x88\x85\x03\xf2\xea\x86\x9a~\x00\x00\x00\x00IEND\xaeB`\x82'  # noqa: B950
        )
        file = io.BytesIO(png_string)

    if file_extension.lower() == 'ico':
        ico_string = (
            b'\x00\x00\x01\x00\x06\x00\x10\x10\x00\x00\x00\x00 \x00V\x00\x00\x00f\x00\x00\x00\x18\x18\x00\x00\x00'
            b'\x00 \x00`\x00\x00\x00\xbc\x00\x00\x00  \x00\x00\x00\x00 \x00h\x00\x00\x00\x1c\x01\x00\x0000\x00\x00'
            b'\x00\x00 \x00\x89\x00\x00\x00\x84\x01\x00\x00@@\x00\x00\x00\x00 \x00\xce\x00\x00\x00\r\x02\x00\x00\x80'
            b'\x80\x00\x00\x00\x00 \x00\x86\x01\x00\x00\xdb\x02\x00\x00\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00'
            b'\x00\x10\x00\x00\x00\x10\x08\x06\x00\x00\x00\x1f\xf3\xffa\x00\x00\x00\x1dIDATx\x9cc\xfc\xcf\xc0\xf0'
            b'\x9f\x81\x02\xc0D\x89\xe6Q\x03F\r\x185`0\x19\x00\x00Xm\x02\x1e\xf5\xcc\xcf\xa2\x00\x00\x00\x00IEND'
            b'\xaeB`\x82\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x18\x00\x00\x00\x18\x08\x06\x00\x00\x00'
            b"\xe0w=\xf8\x00\x00\x00'IDATx\x9c\xed\xcd1\x01\x00\x00\x08\xc3\xb0\x81\x7f\xcf`\x02\xbeT@S\x93L\x1e"
            b'\xeb\xcf9\x00\x00\x00\x00\x00\x00\xc0]\x0b\xfd;\x02.l7\x0f\x82\x00\x00\x00\x00IEND\xaeB`\x82\x89PNG'
            b'\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00 \x00\x00\x00 \x08\x06\x00\x00\x00szz\xf4\x00\x00\x00/IDATx'
            b'\x9c\xed\xce1\x01\x000\x0c\x8006\xff\x9e[\x19}\x82\x01\xf2\xa6\xa6\xc3\xfe\xe5\x1c\x00\x00\x00\x00\x00'
            b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\xa0j\x010\xe3\x02>6\x99^\xb1\x00\x00\x00\x00IEND\xaeB`\x82'
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x000\x00\x00\x000\x08\x06\x00\x00\x00W\x02\xf9\x87\x00'
            b'\x00\x00PIDATx\x9c\xed\xcfA\r\x00 \x10\xc0\xb0\x03\xff\x9eA\x04\x8f\x86dU\xb0\xad3s\xe6c[\x07'
            b'\xbcj@k@k@k@k@k@k@k@k@k@k@k@k@k@k@k@k@k@k@k@k@k@k@\xbb\x04v\x02^\xea\xbe\xe2<\x00\x00\x00\x00IEND'
            b'\xaeB`\x82\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00@\x00\x00\x00@\x08\x06\x00\x00\x00\xaaiq\xde'
            b'\x00\x00\x00\x95IDATx\x9c\xed\xd0A\x11\x00 \x0c\xc0\xb0\x81\x7f\xcfCF\x1e4\nz=;\xb3\xf3\xb1\xab\x03'
            b'\xb4\x06\xe8\x00\xad\x01:@k\x80\x0e\xd0\x1a\xa0\x03\xb4\x06\xe8\x00\xad\x01:@k\x80\x0e\xd0\x1a\xa0'
            b'\x03\xb4\x06\xe8\x00\xad\x01:@k\x80\x0e\xd0\x1a\xa0\x03\xb4\x06\xe8\x00\xad\x01:@k\x80\x0e\xd0\x1a\
            xa0\x03\xb4\x06\xe8\x00\xad\x01:@k\x80\x0e\xd0\x1a\xa0\x03\xb4\x06\xe8\x00\xad\x01:@k\x80\x0e\xd0\x1a\
            xa0\x03\xb4\x06\xe8\x00\xad\x01:@k\x80\x0e\xd0\x1a\xa0\x03\xb4\x06\xe8\x00\xad\x01:@k\x80\x0e\xd0\x1eS5'
            b'\x02~\xe0\xd9QF\x00\x00\x00\x00IEND\xaeB`\x82\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x80\x00'
            b'\x00\x00\x80\x08\x06\x00\x00\x00\xc3>a\xcb\x00\x00\x01MIDATx\x9c\xed\xd21\x01\x00 \x0c\xc0\xb0\x81\
            x7f\xcfC\x06G\x13\x05=zvf\x87\xac\xfb;\x80\xbf\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01\
            xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\
            x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\x19 '
            b'\xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g\
            x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01'
            b'\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\
            x06\x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\
            x19 \xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g'
            b'\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\x01\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x883@\x9c\
            x01\xe2\x0c\x10g\x808\x03\xc4\x19 \xce\x00q\x06\x88{`\x05\x02\xfev\x19\xdc<\x00\x00\x00\x00IEND\xaeB`'
            b'\x82'  # noqa: B950
        )
        file = io.BytesIO(ico_string)

    file.name = f'test.{file_extension}'
    file.seek(0)

    return file


@pytest.mark.asyncio
class TestExtractedImagesToDeleteIds:
    @staticmethod
    def _get_images_post_intro_protocol(is_fake=False):
        body = {'images_to_delete_ids': ['one'] if is_fake else [1, 2]}

        def json_():
            return body

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'intro_method,is_fake,expected_error',
        [
            # ExtractedImagesToDeleteIds with valid protocol
            (
                '_get_images_post_intro_protocol',
                False,
                not_raises(JsonBadRequest),
            ),
            # ExtractedImagesToDeleteIds with invalid data type
            (
                '_get_images_post_intro_protocol',
                True,
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_images_to_delete_ids(
        self, intro_method, is_fake, expected_error
    ):
        extractor = ExtractedImagesToDeleteIds()

        intro_protocol = getattr(self, intro_method)(is_fake)
        extractor.input(intro_protocol)

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedImagesToDeleteIdsProtocol)
            assert bool(result.images_to_delete_ids) != is_fake


@pytest.mark.asyncio
class TestUploadedImage:
    @staticmethod
    def _get_images_storage_service_protocol(client):
        return ImagesStorageServiceProtocol(client=client)

    @staticmethod
    def _get_extracted_image_protocol(no_image):
        image = None if no_image else generate_image('png').read()
        return ExtractedImageProtocol(
            image=image, image_filename='filename.jpg'
        )

    @staticmethod
    def _get_extracted_image_fields_protocol(entity_name):
        fields = {
            'order': 1,
            'entity_id': 1,
            'entity_type': entity_name,
        }
        return ExtractedImageFieldsProtocol(
            image_fields=ImageFieldsInputModel(**fields)
        )

    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            """
            select  a.*, r.role_type, o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    "role" r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            order   by random()
            limit   1;
            """
        )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'entity_name,is_transformation_added,no_image',
        [
            (ImageEntityTypes.SPACE.value, True, False),
            (ImageEntityTypes.VENUE.value, True, False),
            (ImageEntityTypes.ACCOUNT.value, False, False),
            (ImageEntityTypes.FEEDBACK.value, False, False),
            (ImageEntityTypes.FEEDBACK.value, False, True),
        ],
    )
    async def test_uploaded_image(
        self,
        db_protocol_rollback,  # conftest fixture
        patched_imagekit_client,  # conftest fixture
        entity_name,
        is_transformation_added,
        no_image,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        store = UploadedImage(request=req)

        extracted_storage_service = self._get_images_storage_service_protocol(
            patched_imagekit_client
        )
        store.input(extracted_storage_service)
        assert not store.is_active()

        extracted_image_protocol = self._get_extracted_image_protocol(no_image)
        store.input(extracted_image_protocol)
        assert not store.is_active()

        extracted_image_fields_protocol = (
            self._get_extracted_image_fields_protocol(entity_name)
        )
        store.input(extracted_image_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, UploadedImageProtocol)

        if not no_image:
            assert result.upload_meta
            assert result.upload_meta['url']
            assert result.upload_meta['name']
            assert result.upload_meta['fileId']
            assert result.upload_meta['thumbnailUrl']

            # check the image transformation URL parameters are added only to space and venue images
            assert (
                bool(result.upload_meta.get('transformation'))
                == is_transformation_added
            )
        else:
            assert not result.upload_meta


@pytest.mark.asyncio
class TestUpdatedChatAvatar:
    _image_record = {
        'image_id': 14,
        'entity_id': 1,
        'entity_type': 'ACCOUNT',
        'order': 0,
        'image_url': 'https://media.asq.global/account/348etysgkzvn.jpg',
    }

    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            order   by random()
            limit   1;
            """
        )
        assert account
        return AccountModel(**account)

    def _get_created_image_protocol(self):
        return ImageProtocol(image=ImageModel(**self._image_record))

    @pytest.mark.parametrize(
        'is_avatar_image',
        [
            # The created image has `ACCOUNT` type
            True,
            # The created image is not an avatar
            False,
        ],
    )
    async def test_updated_chat_avatar(
        self,
        mocked_chat_client,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        is_avatar_image,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        store = UpdatedChatAvatar(request=req)

        created_image_protocol = self._get_created_image_protocol()
        store.input(created_image_protocol)
        assert store.is_active()

        if not is_avatar_image:
            created_image_protocol.image.entity_type = ImageEntityTypes.SPACE

        result = await store.output()
        assert isinstance(result, UpdatedChatAvatarProtocol)
        assert result.is_updated == is_avatar_image


@pytest.mark.asyncio
class TestDeletedImage:
    @staticmethod
    def _get_images_storage_service_protocol(client):
        return ImagesStorageServiceProtocol(client=client)

    @staticmethod
    def _get_feedbacks_protocol(test_case):
        feedback = {
            'feedback_id': 1,
            'feedback': 'Some text',
            'user_name': 'John Doe',
            'user_company_name': 'Company',
            'user_company_position': None,
            'avatar_url': None,
            'avatar_image_id': None,
            'user_role': UserRoleStates.BOOKER.value,
        }

        if test_case == 'has_feedback_image':
            feedback['avatar_image_id'] = '5f1578c02f49a711ef8b00b0'

        feedbacks = [FeedbackModel.model_validate(feedback)]

        if test_case == 'no_feedbacks':
            feedbacks = []

        if test_case == 'has_feedback_images':
            feedback['avatar_image_id'] = '5f1578c02f49a711ef8b00b0'
            feedbacks = [
                FeedbackModel.model_validate(feedback),
                FeedbackModel.model_validate(feedback),
            ]

        return FeedbacksProtocol(feedbacks=feedbacks)

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_feedback_image',
            'has_feedback_images',
            'no_feedbacks',
        ],
    )
    async def test_deleted_image(self, patched_imagekit_client, test_case):
        storage_deleted_files = DeletedImage()

        images_storage_service_protocol = (
            self._get_images_storage_service_protocol(patched_imagekit_client)
        )
        storage_deleted_files.input(images_storage_service_protocol)

        feedbacks_protocol = self._get_feedbacks_protocol(test_case)
        storage_deleted_files.input(feedbacks_protocol)
        assert storage_deleted_files.is_active()

        result = await storage_deleted_files.output()
        assert isinstance(result, StorageDeletedFilesProtocol)
        assert bool(result.are_files_deleted) == (
            test_case in ('has_feedback_image', 'has_feedback_images')
        )


@pytest.mark.asyncio
class TestCreatedImageRecord:
    @staticmethod
    async def _get_uploaded_image_protocol(
        test_case,
        test_case_entity_map,
        conn,
        account_id,
    ):
        upload_meta = {
            'imagePath': '/images/img_D1UAZ45Ey.jpg',
            'size': 59908,
            'height': 300,
            'width': 300,
            'fileId': 'JwWDMf2julJLZR1UAZ45Eyhgty755',
            'fileFolder': '/JwWDMf2julJLZR/images/img_D1UAZ45Ey.jpg/',
            'thumbnailUrl': (
                'https://media.asq.global/tr:n-media_library_'
                'thumbnail/images/img_D1UAZ45Ey.jpg'
            ),
            'url': 'https://media.asq.global/images/img_D1UAZ45Ey.jpg',
            'name': 'img_D1UAZ45Ey.jpg',
            'transformation': '',
            'label_id': 1,
        }

        if test_case != 'not_linked_image':
            entity_type = test_case_entity_map.get(test_case)
            upload_meta['entity_type'] = entity_type

            if entity_type == ImageEntityTypes.ACCOUNT:
                upload_meta['entity_id'] = account_id
            elif entity_type == ImageEntityTypes.ORGANISATION:
                upload_meta['entity_id'] = await conn.fetchval(
                    """
                    select  o.organisation_id
                    from    organisation o
                    order   by random()
                    limit   1;
                    """
                )
            elif entity_type == ImageEntityTypes.SPACE:
                upload_meta['entity_id'] = await conn.fetchval(
                    """
                    select  s.space_id
                    from    "space" s
                    order   by random()
                    limit   1;
                    """
                )
            elif entity_type == ImageEntityTypes.VENUE:
                upload_meta['entity_id'] = await conn.fetchval(
                    """
                    select  v.venue_id
                    from    venue v
                    order   by random()
                    limit   1;
                    """
                )

        return UploadedImageProtocol(upload_meta=upload_meta)

    @pytest.mark.parametrize(
        'test_case',
        [
            'account_image',
            'space_image',
            'venue_image',
            'organisation_image',
            'not_linked_image',
        ],
    )
    async def test_created_image_record(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        mocked_aiohttp_request['account'] = account_protocol.account
        store = CreatedImageRecord(request=mocked_aiohttp_request)

        test_case_entity_map = {
            'account_image': ImageEntityTypes.ACCOUNT,
            'space_image': ImageEntityTypes.SPACE,
            'venue_image': ImageEntityTypes.VENUE,
            'organisation_image': ImageEntityTypes.ORGANISATION,
        }

        store.input(db_protocol_rollback)
        assert not store.is_active()

        uploaded_image_protocol = await self._get_uploaded_image_protocol(
            test_case,
            test_case_entity_map,
            conn,
            account_protocol.account.account_id,
        )
        store.input(uploaded_image_protocol)
        assert store.is_active()

        result = await store.output()

        assert isinstance(result, ImageProtocol)
        assert result.image
        print(result.image)
        print(account_protocol.account.account_id)
        assert (
            result.image.entity_id is None
            if test_case == 'not_linked_image'
            else 1
        )
        assert result.image.entity_type == test_case_entity_map.get(test_case)
        assert (
            result.image.image_url
            == uploaded_image_protocol.upload_meta['url']
        )

        if test_case == 'account_image':
            # check there is only one image for the account remained
            assert (
                await conn.fetchval(
                    """
                select  count(1)
                from    image
                where   entity_id = $1
                and     entity_type = 'ACCOUNT';
                """,
                    account_protocol.account.account_id,
                )
                == 1
            )


@pytest.mark.asyncio
class TestSpecificImage:
    @staticmethod
    async def _get_extracted_image_id_protocol(conn):
        image_id = await conn.fetchval(
            """
            select image_id from image order by random() limit 1;
            """
        )
        assert image_id
        return ExtractedImageIdProtocol(image_id=image_id)

    @pytest.mark.parametrize(
        'is_fake,expected_error',
        [
            (False, not_raises(Exception)),
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_image(
        self,
        db_protocol_rollback,  # conftest fixture
        is_fake,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        specific_image = SpecificImage()

        specific_image.input(db_protocol_rollback)
        assert not specific_image.is_active()

        extracted_image_id_protocol = (
            ExtractedImageIdProtocol(image_id=999999)
            if is_fake
            else await self._get_extracted_image_id_protocol(conn)
        )

        specific_image.input(extracted_image_id_protocol)
        assert specific_image.is_active()

        with expected_error:
            result = await specific_image.output()
            assert isinstance(result, ImageProtocol)
            assert result.image.image_url


@pytest.mark.asyncio
class TestAllImages:
    @staticmethod
    async def _get_extracted_venue_id_protocol(conn):
        venue_id = await conn.fetchval(
            """
            select  i.entity_id
            from    image i
            join    venue v on v.venue_id = i.entity_id
            where   i.entity_type = 'VENUE'
            limit   1;
            """
        )
        assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @staticmethod
    async def _get_extracted_space_id_protocol(conn):
        space_id = await conn.fetchval(
            """
            select  i.entity_id
            from    image i
            join    "space" s on s.space_id = i.entity_id
            where   i.entity_type = 'SPACE'
            limit   1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_invalid_space_id_protocol(conn):
        return ExtractedSpaceIdProtocol(space_id=999999)

    @pytest.mark.parametrize(
        'entity_protocol,expected_error',
        [
            # Venue with images
            (
                '_get_extracted_venue_id_protocol',
                not_raises(NotFoundError),
            ),
            # Space with images
            (
                '_get_extracted_space_id_protocol',
                not_raises(NotFoundError),
            ),
            # Invalid entity ID
            ('_get_invalid_space_id_protocol', pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_images(
        self,
        db_protocol_rollback,  # conftest fixture
        entity_protocol,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        all_images = AllImages()

        all_images.input(db_protocol_rollback)
        assert not all_images.is_active()

        valid_entity_id_protocol = await getattr(self, entity_protocol)(conn)
        all_images.input(valid_entity_id_protocol)
        assert all_images.is_active()

        with expected_error:
            result = await all_images.output()
            assert isinstance(result, ImagesProtocol)
            assert result.images


@pytest.mark.asyncio
class TestAllStorageImages:
    HEIGHT = 320
    WIDTH = 420

    def _get_extracted_image_fields_protocol(self):
        return ExtractedImageFieldsProtocol(
            image_fields=ImageFieldsInputModel.model_validate(
                {
                    'height': self.HEIGHT,
                    'width': self.WIDTH,
                    'entity_id': 1,
                    'entity_type': 'VENUE',
                }
            )
        )

    @staticmethod
    async def _get_extracted_images_ids_protocol(conn, is_fake=False):
        if not is_fake:
            records = await conn.fetch(
                """
                select image_id from image order by random() limit 2;
                """
            )
            assert records
            images_ids = [record.get('image_id') for record in records]
        else:
            images_ids = [1, 999999]
        return ExtractedImagesIdsProtocol(images_ids=images_ids)

    @pytest.mark.parametrize(
        'is_fake,expected_error',
        [
            (False, not_raises(NotFoundError)),
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_storage_images(
        self,
        db_protocol_rollback,  # conftest fixture
        is_fake,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        all_images = AllStorageImages()

        all_images.input(db_protocol_rollback)
        assert not all_images.is_active()

        extracted_image_fields_protocol = (
            self._get_extracted_image_fields_protocol()
        )
        all_images.input(extracted_image_fields_protocol)
        assert not all_images.is_active()

        extracted_images_ids_protocol = (
            await self._get_extracted_images_ids_protocol(conn, is_fake)
        )
        all_images.input(extracted_images_ids_protocol)
        assert all_images.is_active()

        with expected_error:
            result = await all_images.output()
            assert isinstance(result, ImagesProtocol)
            assert result.images

            # check the image dimension parameters are added to the image url
            assert str(self.HEIGHT) in result.images[0].image_url
            assert str(self.WIDTH) in result.images[0].image_url


@pytest.mark.asyncio
class TestBulkDeletedAllImages:
    _image_url: str = 'https://media.asq.global/images/img_xt93kNJ5T.jpg'

    @staticmethod
    async def _get_space_id_with_images_protocol(conn):
        space_id = await conn.fetchval(
            """
            select  i.entity_id
            from    image i
            join    "space" s on s.space_id = i.entity_id
            where   i.entity_type = 'SPACE'
            order   by random()
            limit   1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    async def _get_extracted_images_to_delete_ids_protocol(
        self,
        conn,
        space_id,
        deleted_images_limit,
        is_fake_images_ids,
    ):
        if is_fake_images_ids:
            return ExtractedImagesToDeleteIdsProtocol(
                images_to_delete_ids=[1, 999999]
            )

        if space_id:
            # delete all space images if exist
            await conn.execute(
                """
                delete from image i
                where i.entity_type = 'SPACE'
                and   i.entity_id = $1
                """,
                space_id,
            )

            # insert new images for selected space
            images_ids = await conn.fetch(
                """
                insert into image (entity_id, entity_type, image_url)
                select  $1
                ,       'SPACE'
                ,       $2::JSONB
                from generate_series(1, 4)
                returning image.image_id
                """,
                space_id,
                self._image_url,
            )
            assert images_ids

            # fetch the limited number of space images to delete
            images_ids = [image.get('image_id') for image in images_ids]
            images_ids = (
                images_ids[:deleted_images_limit]
                if deleted_images_limit
                else images_ids
            )

        else:
            images_ids = [1, 2, 3]
        return ExtractedImagesToDeleteIdsProtocol(
            images_to_delete_ids=images_ids
        )

    @pytest.mark.parametrize(
        'is_fake_space_id,is_fake_images_ids,expected_error,deleted_images_limit',
        [
            # Valid images to delete IDs
            (False, False, not_raises(NotFoundError), 1),
            # Invalid images to delete IDs
            (False, True, pytest.raises(NotFoundError), 2),
            # Invalid space ID
            (True, False, pytest.raises(NotFoundError), 3),
            # Deleting all the images (limit 0 is for all) -- must raise ConflictStateError
            (False, False, pytest.raises(ConflictStateError), 0),
        ],
    )
    async def test_bulk_deleted_all_images(
        self,
        db_protocol_rollback,  # conftest fixture
        is_fake_space_id,
        is_fake_images_ids,
        expected_error,
        deleted_images_limit,
    ):
        conn = db_protocol_rollback.connection

        bulk_deleted = BulkDeletedAllImages()

        bulk_deleted.input(db_protocol_rollback)
        assert not bulk_deleted.is_active()

        if not is_fake_space_id:
            space_id_protocol = await self._get_space_id_with_images_protocol(
                conn
            )
            space_id = space_id_protocol.space_id
        else:
            space_id_protocol = ExtractedSpaceIdProtocol(space_id=999999)
            space_id = 0
        bulk_deleted.input(space_id_protocol)
        assert not bulk_deleted.is_active()

        extracted_images_ids_protocol = (
            await self._get_extracted_images_to_delete_ids_protocol(
                conn,
                space_id,
                deleted_images_limit,
                is_fake_images_ids,
            )
        )
        bulk_deleted.input(extracted_images_ids_protocol)
        assert bulk_deleted.is_active()

        with expected_error:
            result = await bulk_deleted.output()
            assert isinstance(result, BulkDeletedImagesProtocol)
            assert result.images_to_delete_ids


@pytest.mark.asyncio
class TestBulkDeletedEntityImages:
    @staticmethod
    async def _get_space_protocol(conn):
        space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            join    image i on s.space_id = i.entity_id and i.entity_type = 'SPACE'::imageentitytypes
            order   by random()
            limit   1;
            """
        )
        assert space
        return SpaceProtocol(space=SpaceModel(**space))

    @staticmethod
    async def _get_venue_protocol(conn):
        venue = await conn.fetchrow(
            """
            select  v.venue_id
            ,       v.venue_name
            ,       v.geo_id
            ,       array[]::varchar[] as working_time
            ,       v.organisation_id
            ,       v.allow_customer_catering
            ,       v.contact_name
            ,       v.contact_email
            ,       v.venue_slug
            ,       v.venue_url
            ,       v.venue_type
            ,       v.is_active
            ,       array[]::varchar[] as venue_images
            from    venue v
            join    geo g on v.geo_id = g.geo_id
            order   by random()
            limit   1;
            """
        )
        assert venue
        return VenueProtocol(venue=VenueModel(**venue))

    @staticmethod
    async def _get_extracted_account_id_protocol(conn):
        account_id = await conn.fetchval(
            """
            select  a.account_id
            from    account a
            join    image i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
            order   by random()
            limit   1;
            """
        )
        assert account_id
        return ExtractedAccountIdProtocol(account_id=account_id)

    @staticmethod
    async def _get_extracted_collection_id_protocol(conn):
        collection_id = await conn.fetchval(
            """
            select  c.collection_id
            from    collection c
            join    image i on c.collection_id = i.entity_id and i.entity_type = 'ORGANISATION'::imageentitytypes
            order   by random()
            limit   1;
            """
        )
        assert collection_id
        return ExtractedCollectionIdProtocol(collection_id=collection_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'deleted_space_images',
            'deleted_space_images_no_space',
            'deleted_venue_images',
            'deleted_venue_images_no_venue',
            'deleted_account_avatar',
            'deleted_collection_logo',
        ],
    )
    async def test_bulk_deleted_entity_images(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = BulkDeletedEntityImages()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        entity_protocol = None
        entity_id = None
        entity_type = None

        if test_case == 'deleted_space_images':
            entity_protocol = await self._get_space_protocol(conn)
            entity_id = entity_protocol.space.space_id
            entity_type = ImageEntityTypes.SPACE.value
        elif test_case == 'deleted_space_images_no_space':
            entity_protocol = SpaceProtocol(space=None)
            entity_type = ImageEntityTypes.SPACE.value
        elif test_case == 'deleted_venue_images':
            entity_protocol = await self._get_venue_protocol(conn)
            entity_id = entity_protocol.venue.venue_id
            entity_type = ImageEntityTypes.VENUE.value
        elif test_case == 'deleted_venue_images_no_venue':
            entity_protocol = VenueProtocol(venue=None)
            entity_type = ImageEntityTypes.VENUE.value
        elif test_case == 'deleted_account_avatar':
            entity_protocol = await self._get_extracted_account_id_protocol(
                conn
            )
            entity_id = entity_protocol.account_id
            entity_type = ImageEntityTypes.ACCOUNT.value
        elif test_case == 'deleted_collection_logo':
            entity_protocol = await self._get_extracted_collection_id_protocol(
                conn
            )
            entity_id = entity_protocol.collection_id
            entity_type = ImageEntityTypes.ORGANISATION.value

        store.input(entity_protocol)
        assert store.is_active()

        if test_case not in (
            'deleted_space_images_no_space',
            'deleted_venue_images_no_venue',
        ):
            # check the entity has images before the store execution
            assert await conn.fetchval(
                """
                select  1
                from    image i
                where   i.entity_id = $1
                and     i.entity_type = $2;
                """,
                entity_id,
                entity_type,
            )

        result = await store.output()
        assert isinstance(result, BulkDeletedImagesProtocol)
        assert bool(result.images_to_delete_ids) == (
            test_case
            not in (
                'deleted_space_images_no_space',
                'deleted_venue_images_no_venue',
            )
        )

        if test_case not in (
            'deleted_space_images_no_space',
            'deleted_venue_images_no_venue',
        ):
            # check there are no entity images left after the store execution
            assert not await conn.fetchval(
                """
                select  1
                from    image i
                where   i.entity_id = $1
                and     i.entity_type = $2;
                """,
                entity_id,
                entity_type,
            )


class BulkLinkedSpaceImagesTestCase(enum.Enum):
    ADD_FIRST_SPACE_IMAGE = enum.auto()
    ADD_ONE_MORE_SPACE_IMAGE = enum.auto()
    NO_SUCH_IMAGE_ID = enum.auto()
    NO_SUCH_SPACE_ID = enum.auto()


@pytest.mark.asyncio
class TestBulkLinkedSpaceImages:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        if test_case == BulkLinkedSpaceImagesTestCase.NO_SUCH_SPACE_ID:
            space_id = 999999
        else:
            # get space ID with images
            space_id = await conn.fetchval(
                """
                select  i.entity_id
                from    image i
                join    "space" s on s.space_id = i.entity_id
                where   i.entity_type = 'SPACE'
                order   by random()
                limit   1;
                """
            )
            assert space_id

            if (
                test_case
                == BulkLinkedSpaceImagesTestCase.ADD_FIRST_SPACE_IMAGE
            ):
                # delete all space images if exist
                await conn.execute(
                    """
                    delete from image i
                    where i.entity_type = 'SPACE'
                    and   i.entity_id = $1
                    """,
                    space_id,
                )
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_extracted_images_ids_protocol(conn, test_case):
        # get any random image ID
        image_id = await conn.fetchval(
            """
            select  i.image_id
            from    image i
            where   i.entity_type = 'SPACE'::imageentitytypes
            order   by random()
            limit   1;
            """
        )
        assert image_id

        if test_case == BulkLinkedSpaceImagesTestCase.NO_SUCH_IMAGE_ID:
            image_id = 999999

        return ExtractedImagesIdsProtocol(images_ids=[image_id])

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                BulkLinkedSpaceImagesTestCase.ADD_FIRST_SPACE_IMAGE,
                not_raises(Exception),
            ),
            (
                BulkLinkedSpaceImagesTestCase.ADD_ONE_MORE_SPACE_IMAGE,
                not_raises(Exception),
            ),
            (
                BulkLinkedSpaceImagesTestCase.NO_SUCH_IMAGE_ID,
                pytest.raises(NotFoundError),
            ),
            (
                BulkLinkedSpaceImagesTestCase.NO_SUCH_SPACE_ID,
                pytest.raises(NotFoundError),
            ),
        ],
    )
    async def test_bulk_linked_space_images(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = BulkLinkedSpaceImages()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        space_id = extracted_space_id_protocol.space_id
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        extracted_images_ids_protocol = (
            await self._get_extracted_images_ids_protocol(conn, test_case)
        )
        store.input(extracted_images_ids_protocol)
        assert store.is_active()

        existing_space_images_number = await conn.fetchval(
            """
            select  count(1)
            from    image i
            where   i.entity_id = $1
            and     i.entity_type = 'SPACE';
            """,
            space_id,
        )

        expected_order_number = {
            BulkLinkedSpaceImagesTestCase.ADD_FIRST_SPACE_IMAGE: existing_space_images_number,
            BulkLinkedSpaceImagesTestCase.ADD_ONE_MORE_SPACE_IMAGE: existing_space_images_number,
        }

        with expected_error:
            result = await store.output()
            assert isinstance(result, ImagesProtocol)
            assert result.images

            # check the image order is correct
            assert result.images[0].order == expected_order_number[test_case]
            assert result.images[0].image_url


class BulkUpdateLinkedSpaceImagesTestCase(enum.Enum):
    UPDATE_ALL_SPACE_IMAGES_ORDER = enum.auto()
    NO_EXTRACTED_IMAGE_IDS = enum.auto()
    NO_SUCH_SPACE_ID = enum.auto()
    NO_SUCH_IMAGE_ID = enum.auto()
    SOME_OF_IMAGES_NOT_FOUND = enum.auto()


@pytest.mark.asyncio
class TestBulkUpdateLinkedSpaceImages:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        if test_case == BulkUpdateLinkedSpaceImagesTestCase.NO_SUCH_SPACE_ID:
            space_id = 999999
        else:
            # get space ID with images
            space_id = await conn.fetchval(
                """
                select  i.entity_id
                from    image i
                join    "space" s on s.space_id = i.entity_id
                where   i.entity_type = 'SPACE'
                group by i.entity_id
                having  count(i.image_id) > 2
                order by random()
                limit   1;
                """
            )
            assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_extracted_images_to_update_ids_protocol(
        conn, space_images, test_case
    ):
        images_to_delete_ids = []
        image_ids = []

        if test_case in (
            BulkUpdateLinkedSpaceImagesTestCase.UPDATE_ALL_SPACE_IMAGES_ORDER,
            BulkUpdateLinkedSpaceImagesTestCase.SOME_OF_IMAGES_NOT_FOUND,
        ):
            image_ids = [image['image_id'] for image in space_images[::-1]]
            image_ids.reverse()

            if (
                test_case
                == BulkUpdateLinkedSpaceImagesTestCase.SOME_OF_IMAGES_NOT_FOUND
            ):
                # delete one image that is in the request
                await conn.execute(
                    """
                    delete from image i where i.image_id = $1;
                    """,
                    image_ids[0],
                )
        elif test_case == BulkUpdateLinkedSpaceImagesTestCase.NO_SUCH_IMAGE_ID:
            image_ids = [999999, 888888, 777777]
        elif test_case == BulkUpdateLinkedSpaceImagesTestCase.NO_SUCH_SPACE_ID:
            image_ids = [1, 2, 3]

        return ExtractedImagesToUpdateIdsProtocol(
            images_to_delete_ids=images_to_delete_ids,
            images_ids=image_ids,
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                BulkUpdateLinkedSpaceImagesTestCase.UPDATE_ALL_SPACE_IMAGES_ORDER,
                not_raises(Exception),
            ),
            (
                BulkUpdateLinkedSpaceImagesTestCase.NO_EXTRACTED_IMAGE_IDS,
                pytest.raises(RecordUpdatingError),
            ),
            (
                BulkUpdateLinkedSpaceImagesTestCase.NO_SUCH_SPACE_ID,
                pytest.raises(NotFoundError),
            ),
            (
                BulkUpdateLinkedSpaceImagesTestCase.NO_SUCH_IMAGE_ID,
                pytest.raises(NotFoundError),
            ),
            (
                BulkUpdateLinkedSpaceImagesTestCase.SOME_OF_IMAGES_NOT_FOUND,
                pytest.raises(NotFoundError),
            ),
        ],
    )
    async def test_connected_uploaded_images(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = ConnectedUploadedImages()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(conn, test_case)
        )
        space_id = extracted_space_id_protocol.space_id
        store.input(extracted_space_id_protocol)
        assert not store.is_active()

        # get space image / order mapping
        space_images = await conn.fetch(
            """
            select  i.*
            from    image i
            where   i.entity_id = $1
            and     i.entity_type = $2;
            """,
            space_id,
            ImageEntityTypes.SPACE.value,
        )
        mapping = {image['image_id']: image['order'] for image in space_images}

        extracted_images_to_update_ids_protocol = (
            await self._get_extracted_images_to_update_ids_protocol(
                conn, space_images, test_case
            )
        )
        store.input(extracted_images_to_update_ids_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, ImagesProtocol)

            if test_case in (
                BulkUpdateLinkedSpaceImagesTestCase.NO_EXTRACTED_IMAGE_IDS,
                BulkUpdateLinkedSpaceImagesTestCase.NO_SUCH_SPACE_ID,
            ):
                assert not result.images
            else:
                assert result.images

                # check the images order is updated
                new_images_order_mapping = {
                    image.image_id: image.order for image in result.images
                }

                assert dict(sorted(mapping.items())) != dict(
                    sorted(new_images_order_mapping.items())
                )


@pytest.mark.asyncio
class TestBulkLinkedImages:
    @staticmethod
    async def _get_extracted_space_id_protocol(conn, test_case):
        if test_case == 'no_space_id':
            return ExtractedSpaceIdProtocol(space_id=None)
        elif test_case == 'invalid_space_id':
            return ExtractedSpaceIdProtocol(space_id=999999)

        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            order by random()
            limit   1;
            """
        )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @staticmethod
    async def _get_extracted_venue_id_protocol(conn, test_case):
        if test_case == 'no_venue_id':
            return ExtractedVenueIdProtocol(venue_id=None)
        elif test_case == 'invalid_venue_id':
            return ExtractedVenueIdProtocol(venue_id=999999)

        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            order by random()
            limit   1;
            """
        )
        assert venue_id
        return ExtractedVenueIdProtocol(venue_id=venue_id)

    @staticmethod
    async def _get_collection_protocol(conn, test_case):
        if test_case == 'no_collection_id':
            return CollectionProtocol(collection=None)

        collection = await conn.fetchrow(
            """
            select      c.collection_id
            ,           c.collection_name
            ,           c.slug
            ,           c.promo_text -> 'nl' as promo_text
            ,           c.about_us -> 'nl' as about_us
            ,           c.has_public_page
            from        collection c
            join        rel_organisation_collection roc on c.collection_id = roc.collection_id
            join        organisation o on roc.organisation_id = o.organisation_id
            order by    random()
            limit       1;
            """
        )
        assert collection
        return CollectionProtocol(collection=CollectionModel(**collection))

    @staticmethod
    async def _get_extracted_images_ids_protocol(conn, test_case, entity_type):
        if test_case == 'no_image_ids':
            return ExtractedImagesIdsProtocol(images_ids=[])
        elif test_case == 'no_images_found':
            return ExtractedImagesIdsProtocol(images_ids=[999999, 888888])

        image_ids = await conn.fetch(
            """
            select  i.image_id
            from    image i
            where   i.entity_type = $1::imageentitytypes
            order by random()
            limit   3;
            """,
            entity_type,
        )
        assert image_ids
        image_ids = [image.get('image_id') for image in image_ids]

        if test_case == 'not_all_images_found':
            invalid_image_id = await conn.fetchval(
                """
                select  i.image_id
                from    image i
                where   i.entity_type != $1::imageentitytypes
                order   by random()
                limit   1;
                """,
                entity_type,
            )
            assert invalid_image_id
            image_ids[0] = invalid_image_id
        return ExtractedImagesIdsProtocol(images_ids=image_ids)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('can_link_images_to_space', not_raises(Exception)),
            ('no_space_id', not_raises(Exception)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
            ('can_link_images_to_venue', not_raises(Exception)),
            ('no_venue_id', not_raises(Exception)),
            ('invalid_venue_id', pytest.raises(NotFoundError)),
            ('can_link_images_to_collection', not_raises(Exception)),
            ('no_collection_id', not_raises(Exception)),
            ('no_image_ids', pytest.raises(RecordCreatingError)),
            ('no_images_found', pytest.raises(NotFoundError)),
            ('not_all_images_found', pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_linked_images(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = BulkLinkedImages()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        entity_id = 999999
        entity_type = ImageEntityTypes.SPACE
        if test_case in (
            'can_link_images_to_space',
            'no_space_id',
            'no_image_ids',
            'invalid_space_id',
        ):
            extracted_space_id_protocol = (
                await self._get_extracted_space_id_protocol(conn, test_case)
            )
            entity_id = extracted_space_id_protocol.space_id
            entity_type = ImageEntityTypes.SPACE
            store.input(extracted_space_id_protocol)
            assert not store.is_active()
        elif test_case in (
            'can_link_images_to_venue',
            'no_venue_id',
            'invalid_venue_id',
            'not_all_images_found',
        ):
            extracted_venue_id_protocol = (
                await self._get_extracted_venue_id_protocol(conn, test_case)
            )
            entity_id = extracted_venue_id_protocol.venue_id
            entity_type = ImageEntityTypes.VENUE
            store.input(extracted_venue_id_protocol)
            assert not store.is_active()
        elif test_case in (
            'can_link_images_to_collection',
            'no_collection_id',
            'no_images_found',
        ):
            collection_protocol = await self._get_collection_protocol(
                conn, test_case
            )
            entity_id = (
                collection_protocol.collection.collection_id
                if collection_protocol.collection
                else None
            )
            entity_type = ImageEntityTypes.ORGANISATION
            store.input(collection_protocol)
            assert not store.is_active()

        extracted_images_ids_protocol = (
            await self._get_extracted_images_ids_protocol(
                conn, test_case, entity_type
            )
        )
        store.input(extracted_images_ids_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, ImagesProtocol)
            assert bool(result.images) == (
                test_case
                in (
                    'can_link_images_to_space',
                    'can_link_images_to_venue',
                    'can_link_images_to_collection',
                )
            )

            for image in result.images:
                assert image.entity_id == entity_id
                assert image.entity_type == entity_type
                assert image.order is not None
