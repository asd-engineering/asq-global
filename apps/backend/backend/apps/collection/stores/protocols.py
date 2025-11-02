"""
backend.apps.collection.stores.protocol
"""

from typing import Optional

from pydantic.dataclasses import dataclass

from backend.apps.collection.models import CollectionModel


@dataclass
class CollectionProtocol:
    """
    Step-component output type
    """

    collection: Optional[CollectionModel]
