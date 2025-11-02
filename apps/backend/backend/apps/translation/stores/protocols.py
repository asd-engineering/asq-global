"""
backend.apps.translation.stores.protocols
"""

from typing import Any, Dict

from pydantic.dataclasses import dataclass


@dataclass
class TranslatedUserInputProtocol:
    """
    Step-component output data type
    """

    translations: Dict[str, Any]
