"""
backend.apps.cms.stores.protocols
"""

from typing import Any, Dict, Optional, List

from pydantic.dataclasses import dataclass


@dataclass
class CMSStoryProtocol:
    """
    Step-component output data type
    """

    story_nl: Optional[Dict[str, Any]]
    story_en: Optional[Dict[str, Any]]


@dataclass
class CMSStoriesProtocol:
    """
    Step-component output data type
    """

    stories_nl: List[Dict[str, Any]]
    stories_en: List[Dict[str, Any]]
    total_pages: int
    per_page: int
