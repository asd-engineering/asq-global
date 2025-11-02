"""
backend.apps.space_feed.views
"""

from backend.apps.sitemap.resources.generate_sitemap import SitemapListing
from backend.utils.views import BaseViewSet


class SitemapViewSet(BaseViewSet, SitemapListing):
    """
    Views for Space Feed
    """

    prefix_api_path = ''
