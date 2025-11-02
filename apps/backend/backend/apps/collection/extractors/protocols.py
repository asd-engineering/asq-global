"""
backend.apps.collection.extractors.protocols
"""

from typing import Optional

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.collection.validators.models import CollectionInputModel


@dataclass
class ExtractedCollectionIdProtocol:
    """
    Step-component output data type
    """

    collection_id: Optional[PositiveInt]


@dataclass
class ExtractedCollectionFieldsProtocol:
    """
    Step-component output data type
    """

    collection_fields: CollectionInputModel
