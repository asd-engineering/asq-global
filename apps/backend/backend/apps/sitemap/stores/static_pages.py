"""
backend.apps.sitemap.stores.static_pages
"""

from datetime import datetime

import pytz

from backend.apps.account.types import LocaleType
from backend.apps.sitemap.models import SitemapRecord
from backend.apps.sitemap.stores.protocols import StaticPagesProtocol
from backend.main import settings
from backend.reflow import Flowable


class AllStaticPages(Flowable):
    """
    ( AllStaticPages ) -> StaticPagesProtocol
    """

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return True

    async def output(self) -> StaticPagesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        now = datetime.now(tz=pytz.UTC)
        pages = []

        pages.extend(
            SitemapRecord(
                link=(
                    f'{settings.SITE_URL}{"" if locale == LocaleType.NL else f"/{locale.lower()}"}'
                ),
                last_modified=now,
                hreflang=locale.lower(),
            )
            for locale in LocaleType
        )

        pages.extend(
            SitemapRecord(
                link=(
                    f'{settings.SITE_URL}{"" if locale == LocaleType.NL else f"/{locale.lower()}"}'
                    f'/hall-of-fame'
                ),
                last_modified=now,
                hreflang=locale.lower(),
            )
            for locale in LocaleType
        )

        pages.extend(
            SitemapRecord(
                link=(
                    f'{settings.SITE_URL}{"" if locale == LocaleType.NL else f"/{locale.lower()}"}'
                    f'/security-policy'
                ),
                last_modified=now,
                hreflang=locale.lower(),
            )
            for locale in LocaleType
        )

        pages.extend(
            SitemapRecord(
                link=(
                    f'{settings.SITE_URL}{"" if locale == LocaleType.NL else f"/{locale.lower()}"}'
                    f'/about-us'
                ),
                last_modified=now,
                hreflang=locale.lower(),
            )
            for locale in LocaleType
        )

        pages.extend(
            SitemapRecord(
                link=(
                    f'{settings.SITE_URL}{"" if locale == LocaleType.NL else f"/{locale.lower()}"}'
                    f'/blog'
                ),
                last_modified=now,
                hreflang=locale.lower(),
            )
            for locale in LocaleType
        )

        return StaticPagesProtocol(records=pages)
