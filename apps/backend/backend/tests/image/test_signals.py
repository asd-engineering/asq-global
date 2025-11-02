"""
backend.tests.image.test_signals
"""

import pytest

from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.chat.stores.protocols import UpdatedChatAvatarProtocol
from backend.apps.image.models import ImageModel
from backend.apps.image.signals.bulk_linked import BulkLinked
from backend.apps.image.signals.bulk_linked_ import BulkLinked_
from backend.apps.image.signals.bulk_updated import BulkUpdated
from backend.apps.image.signals.created import Created
from backend.apps.image.signals.deleted_avatar_signal import (
    DeletedAvatarSignal,
)
from backend.apps.image.signals.listed import Listed
from backend.apps.image.signals.listed_ import Listed_
from backend.apps.image.signals.read import Read_, Read
from backend.apps.image.stores.protocols import (
    ImageProtocol,
    ImagesProtocol,
    BulkDeletedImagesProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    _image_record = {
        'image_id': 14,
        'entity_id': 1,
        'entity_type': 'VENUE',
        'order': 1,
        'image_url': 'https://example.com/image.jpg',
    }

    def _get_image_protocol(self):
        return ImageProtocol(image=ImageModel(**self._image_record))

    def _get_images_protocol(self):
        return ImagesProtocol(images=[ImageModel(**self._image_record)])

    @staticmethod
    def _get_updated_chat_avatar_protocol():
        return UpdatedChatAvatarProtocol(is_updated=True)

    @staticmethod
    def _get_bulk_deleted_images_protocol():
        return BulkDeletedImagesProtocol(images_to_delete_ids=['1', '2'])

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (BulkLinked_, '_get_images_protocol', OutroProtocol),
            (
                BulkLinked,
                '_get_images_protocol',
                GraphOutroProtocol,
            ),
            (Created, '_get_image_protocol', OutroProtocol),
            (Listed_, '_get_images_protocol', OutroProtocol),
            (Listed, '_get_images_protocol', GraphOutroProtocol),
            (Read_, '_get_image_protocol', OutroProtocol),
            (Read, '_get_image_protocol', GraphOutroProtocol),
            (BulkUpdated, '_get_images_protocol', OutroProtocol),
            (
                DeletedAvatarSignal,
                '_get_bulk_deleted_images_protocol',
                OutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        if signal_class == Created:
            updated_chat_avatar_protocol = (
                self._get_updated_chat_avatar_protocol()
            )
            signal_.input(updated_chat_avatar_protocol)
            assert not signal_.is_active()

        if signal_class == BulkUpdated:
            bulk_deleted_images_protocol = (
                self._get_bulk_deleted_images_protocol()
            )
            signal_.input(bulk_deleted_images_protocol)
            assert not signal_.is_active()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert result.response is not None
        assert result.is_ready
