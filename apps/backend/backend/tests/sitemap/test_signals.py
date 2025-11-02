"""
backend.tests.sitemap.test_signals
"""

from datetime import datetime

import pytest

from backend.apps.base.protocols import OutroProtocol
from backend.apps.sitemap.models import SitemapRecord
from backend.apps.sitemap.signals.listed import Listed
from backend.apps.sitemap.stores.protocols import (
    LocationLinksProtocol,
    SeoEntityLinksProtocol,
    StoriesProtocol,
    StaticPagesProtocol,
)


@pytest.mark.asyncio
class TestListed:
    @staticmethod
    def _get_location_links_protocol():
        records = [
            SitemapRecord(
                link='http://localhost:3000/customer/venue/iam26eRI/de-dorpsherberg',
                last_modified=datetime.now(),
                hreflang='nl',
            ),
            SitemapRecord(
                link='http://localhost:3000/customer/space/iam26eRI/de-dorpsherberg/102',
                last_modified=datetime.now(),
                hreflang='nl',
            ),
            SitemapRecord(
                link='http://localhost:3000/organisation/iam26eRI/de-dorpsherberg',
                last_modified=datetime.now(),
                hreflang='nl',
            ),
        ]
        return LocationLinksProtocol(records=records)

    @staticmethod
    def _get_seo_entity_links_protocol():
        records = [
            SitemapRecord(
                link='http://localhost:3000/locations/zuid-holland/poeldijk',
                last_modified=datetime.now(),
                hreflang='nl',
            )
        ]
        return SeoEntityLinksProtocol(records=records)

    @staticmethod
    def _get_stories_protocol():
        records = [
            SitemapRecord(
                link='http://localhost:3000/blog/waarom-in-persoon-vergaderen-beter-is-als-online',
                last_modified=datetime.now(),
                hreflang='nl',
            )
        ]
        return StoriesProtocol(records=records)

    @staticmethod
    def _get_static_pages_protocol():
        records = [
            SitemapRecord(
                link='http://localhost:3000/hall-of-fame',
                last_modified=datetime.now(),
                hreflang='nl',
            )
        ]
        return StaticPagesProtocol(records=records)

    async def test_listed(self):
        signal_ = Listed()

        seo_entity_links_protocol = self._get_seo_entity_links_protocol()
        signal_.input(seo_entity_links_protocol)
        assert not signal_.is_active()

        stories_protocol = self._get_stories_protocol()
        signal_.input(stories_protocol)
        assert not signal_.is_active()

        static_pages_protocol = self._get_static_pages_protocol()
        signal_.input(static_pages_protocol)
        assert not signal_.is_active()

        location_links_protocol = self._get_location_links_protocol()
        signal_.input(location_links_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, OutroProtocol)
        assert hasattr(result, 'response')
        assert result.is_ready
