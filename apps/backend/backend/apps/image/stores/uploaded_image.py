"""
backend.apps.image.stores.uploaded_image
"""

import uuid
from base64 import b64encode
from typing import Any, Dict

from imagekitio.models.UploadFileRequestOptions import UploadFileRequestOptions
from imagekitio.models.results.UploadFileResult import UploadFileResult

from backend.apps.image.extractors.protocols import (
    ExtractedImageProtocol,
    ExtractedImageFieldsProtocol,
)
from backend.apps.image.stores.protocols import (
    UploadedImageProtocol,
    ImagesStorageServiceProtocol,
)
from backend.apps.image.types import ImageEntityTypes
from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.requests_mocks import MOCKED_UPLOAD_IMAGE_RESPONSE


class UploadedImage(Flowable):
    """
    ExtractedImageFieldsProtocol |
    ImagesStorageServiceProtocol |
    ExtractedImageProtocol -> ( UploadedImage ) -> UploadedImageProtocol
    """

    # Inputs
    _extracted_image: ExtractedImageProtocol
    _extracted_image_fields: ExtractedImageFieldsProtocol
    _images_storage_service: ImagesStorageServiceProtocol

    async def output(self) -> UploadedImageProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account = self._request.get('account')
        account_id = account.account_id
        organisation_id = account.organisation_id
        filename = self._extracted_image.image_filename
        img_ext = filename.split('.')[-1]
        entity_name = self._extracted_image_fields.image_fields.entity_type
        image = self._extracted_image.image

        if not image:
            return UploadedImageProtocol(upload_meta={})

        if entity_name == ImageEntityTypes.ACCOUNT:
            folder = f'/{settings.IMAGEKIT_ENV}/account/{account_id}/'
        elif entity_name == ImageEntityTypes.FEEDBACK:
            folder = f'/{settings.IMAGEKIT_ENV}/feedback/'
        else:
            folder = (
                f'/{settings.IMAGEKIT_ENV}/organisation/{organisation_id}/'
            )

        try:
            image_encoded = b64encode(image)
            image_prefix = uuid.uuid4()
            base_filename = f'img_{image_prefix}.{img_ext}'
            options = UploadFileRequestOptions(
                folder=folder, use_unique_file_name=True
            )

            if settings.MOCK_IMAGEKIT:
                # do not use imagekitio real client, used for cypress tests in CI
                response_metadata: Dict[
                    str, Any
                ] = MOCKED_UPLOAD_IMAGE_RESPONSE.get(
                    'response'
                ).copy()  # nosec
            else:
                result: UploadFileResult = (
                    self._images_storage_service.client.upload_file(
                        file=image_encoded,
                        file_name=base_filename,
                        options=options,
                    )
                )
                response_metadata: Dict[str, Any] = dict(
                    result.response_metadata.raw
                )

            if entity_name in (
                ImageEntityTypes.SPACE,
                ImageEntityTypes.VENUE,
                ImageEntityTypes.SPACE.value,
                ImageEntityTypes.VENUE.value,
            ):
                extended_result = await self.crop_image(response_metadata)
                response_metadata = extended_result

            response_metadata[
                'entity_id'
            ] = self._extracted_image_fields.image_fields.entity_id
            response_metadata[
                'entity_type'
            ] = self._extracted_image_fields.image_fields.entity_type
            response_metadata[
                'order'
            ] = self._extracted_image_fields.image_fields.order
            response_metadata[
                'height'
            ] = self._extracted_image_fields.image_fields.height
            response_metadata[
                'width'
            ] = self._extracted_image_fields.image_fields.width
        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return UploadedImageProtocol(upload_meta=response_metadata)

    async def crop_image(
        self, response_metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Crop the image with Aspect ratio (ar) image transformation method
        https://docs.imagekit.io/features/image-transformations/resize-crop-and-other-transformations#aspect-ratio-ar
        """

        result_url = response_metadata.get('url')
        image_url = self._images_storage_service.client.url(
            {
                'src': f'{result_url}',
                'transformation': [{'ar': '3-2', 'width': 1200}],
            }
        )
        full_image_url = image_url.split('&ik-sdk-version')[0]
        image_url, transformation = full_image_url.split('?')
        response_metadata['url'] = image_url
        response_metadata['transformation'] = transformation
        return response_metadata
