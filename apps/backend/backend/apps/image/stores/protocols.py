"""
backend.apps.image.stores.protocols
"""

from typing import Any, Dict, List, Optional

from imagekitio import ImageKit
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.image.models import ImageModel


@dataclass
class UploadedImageProtocol:
    """
    Step-component output data type
    """

    upload_meta: Dict[str, Any]


@dataclass(config=ArbitraryValidationConfig)
class ImageProtocol:
    """
    Step-component output data type
    """

    image: Optional[ImageModel]


@dataclass(config=ArbitraryValidationConfig)
class ImagesProtocol:
    """
    Step-component output data type
    """

    images: List[ImageModel]


@dataclass
class BulkDeletedImagesProtocol:
    """
    Step-component output data type
    """

    images_to_delete_ids: List[str]


@dataclass
class DeletedEntityImagesFilesProtocol:
    """
    Step-component output data type
    """

    are_deleted: bool


@dataclass
class StorageDeletedFilesProtocol:
    """
    Step-component output data type
    """

    are_files_deleted: bool


@dataclass(config=ArbitraryValidationConfig)
class ImagesStorageServiceProtocol:
    """
    Step-component output data type
    """

    client: ImageKit
