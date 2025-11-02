"""
backend.apps.sitemap.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.sitemap.models import SitemapRecord


@dataclass
class LocationLinksProtocol:
    """
    Step-component output type
    """

    records: List[SitemapRecord]


@dataclass
class SeoEntityLinksProtocol:
    """
    Step-component output type
    """

    records: List[SitemapRecord]


@dataclass
class StoriesProtocol:
    """
    Step-component output type
    """

    records: List[SitemapRecord]


@dataclass
class StaticPagesProtocol:
    """
    Step-component output type
    """

    records: List[SitemapRecord]
