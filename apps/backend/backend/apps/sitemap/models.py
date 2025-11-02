"""
backend.apps.sitemap.models
"""

from datetime import datetime

from pydantic import BaseModel


class SitemapRecord(BaseModel):
    """
    Validation model for the sitemap
    """

    link: str
    last_modified: datetime
    hreflang: str
