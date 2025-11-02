"""
backend.apps.base.extractors.protocols
"""

from pydantic.dataclasses import dataclass

from backend.apps.account.types import LocaleType
from backend.apps.base.validators.models import PaginationModel


@dataclass
class ExtractedPaginationProtocol:
    """
    Step-component output data type
    """

    pagination: PaginationModel


@dataclass
class ExtractedLocaleProtocol:
    """
    Step-component output type
    """

    locale: LocaleType
