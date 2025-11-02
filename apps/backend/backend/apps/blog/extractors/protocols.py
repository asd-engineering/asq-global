"""
backend.apps.blog.extractors.protocols
"""


from pydantic.dataclasses import dataclass


@dataclass
class ExtractedBlogArticleSlugProtocol:
    """
    Step-component output type
    """

    slug: str


@dataclass
class ExtractedCMSPreviewProtocol:
    """
    Step-component output type
    """

    preview: bool = False
