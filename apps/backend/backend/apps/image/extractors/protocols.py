"""
backend.apps.image.extractors.protocols
"""

import imghdr
from typing import List, Optional

from pydantic import field_validator, PositiveInt, ValidationError
from pydantic.dataclasses import dataclass
from pydantic_core.core_schema import FieldValidationInfo

from backend.apps.image.validators.models import ImageFieldsInputModel
from backend.main import settings


@dataclass
class ExtractedImageFieldsProtocol:
    """
    Step-component output data type
    """

    image_fields: ImageFieldsInputModel


@dataclass
class ExtractedImageProtocol:
    """
    Step-component output data type
    """

    image: Optional[bytes]
    image_filename: str

    @field_validator('image')
    def validate_image(
        cls, v: Optional[bytes]  # noqa: B902
    ) -> Optional[bytes]:
        """
        Validate uploaded image file against its type and attributes.
        """

        if not v:
            return v

        file_format = imghdr.what(file=None, h=v)
        is_image = bool(file_format)

        if not is_image:
            raise ValueError('File is not a valid image file.')

        if file_format and file_format.lower() not in settings.IMAGES_FORMAT:
            raise ValidationError(
                f'Image of type {file_format} is not supported.'
            )

        if len(v) > settings.IMAGE_MAX_SIZE:
            raise ValueError(
                f'Image size should be lower than {settings.IMAGE_MAX_SIZE} bytes.'
            )
        return v


@dataclass
class ExtractedImageIdProtocol:
    """
    Step-component output data type
    """

    image_id: Optional[PositiveInt]


@dataclass
class ExtractedImagesIdsProtocol:
    """
    Step-component output data type
    """

    images_ids: List[PositiveInt]


@dataclass
class ExtractedImagesToDeleteIdsProtocol:
    """
    Step-component output data type
    """

    images_to_delete_ids: List[PositiveInt]


@dataclass
class ExtractedImagesToUpdateIdsProtocol:
    """
    Step-component output data type
    """

    images_to_delete_ids: List[PositiveInt]
    images_ids: List[PositiveInt]

    @field_validator('images_ids')
    def validate_images_ids(
        cls, v: List[PositiveInt], info: FieldValidationInfo  # noqa: B902
    ) -> List[PositiveInt]:
        """
        Validate intersection of ids
        """

        if (
            'images_to_delete_ids' in info.data
            and info.data['images_to_delete_ids']
        ):
            for _id in v:
                if _id in info.data['images_to_delete_ids']:
                    raise ValueError(
                        f'Image Id {_id} already exists in images_to_delete_ids'
                    )
        return v
