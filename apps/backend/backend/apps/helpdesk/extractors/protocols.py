"""
backend.apps.helpdesk.extractors.protocols
"""


from pydantic.dataclasses import dataclass


@dataclass
class ExtractedFAQCategorySlugProtocol:
    """
    Step-component output type
    """

    slug: str


@dataclass
class ExtractedFAQStorySlugProtocol:
    """
    Step-component output type
    """

    slug: str


@dataclass
class ExtractedSearchTermProtocol:
    """
    Step-component output type
    """

    search_term: str
