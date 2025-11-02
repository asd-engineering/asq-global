"""
backend.apps.sitemap.stores.all_locations
"""

from datetime import datetime

import pytz

from backend.apps.account.types import LocaleType
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.sitemap.models import SitemapRecord
from backend.apps.sitemap.stores.protocols import (
    LocationLinksProtocol,
    SeoEntityLinksProtocol,
)
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class AllLocationLinks(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        AllLocationLinks
    ) -> LocationLinksProtocol
    """

    SQL_FILE_PATH: str = 'apps/sitemap/queries/all_location_links.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> LocationLinksProtocol:
        """
        Producing strongly typed output for other step-components
        """

        all_resources = []

        try:
            sitemap_records = await self.run_query('fetch_b')
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            now = datetime.now(tz=pytz.UTC)

            for record in sitemap_records:
                url = record.get('url')

                all_resources.extend(
                    SitemapRecord(
                        link=(
                            f'{settings.SITE_URL}/{"" if locale == LocaleType.NL else f"{locale.lower()}/"}'
                            f'{url}'  # region or city page
                        ),
                        last_modified=record.get('ts_updated')
                        or record.get('ts_created')
                        or now,
                        hreflang=locale.lower(),
                    )
                    for locale in LocaleType
                )

            return LocationLinksProtocol(records=all_resources)


class AllSeoEntityLinks(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        AllSeoEntityLinks
    ) -> SeoEntityLinksProtocol
    """

    SQL_FILE_PATH: str = 'apps/sitemap/queries/all_seo_entity_links.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> SeoEntityLinksProtocol:
        """
        Producing strongly typed output for other step-components
        """

        all_resources = []

        try:
            sitemap_records = await self.run_query('fetch_b')
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            now = datetime.now(tz=pytz.UTC)

            all_resources.extend(
                SitemapRecord(
                    link=(
                        f'{settings.SITE_URL}/{"" if locale == LocaleType.NL else f"{locale.lower()}/"}'
                        f'locations'  # locations page
                    ),
                    last_modified=now,
                    hreflang=locale.lower(),
                )
                for locale in LocaleType
            )

            for record in sitemap_records:
                url = record.get('url')

                all_resources.extend(
                    SitemapRecord(
                        link=(
                            f'{settings.SITE_URL}/{"" if locale == LocaleType.NL else f"{locale.lower()}/"}'
                            f'{url}'  # venue or space page
                        ),
                        last_modified=record.get('ts_updated')
                        or record.get('ts_created')
                        or now,
                        hreflang=locale.lower(),
                    )
                    for locale in LocaleType
                )

            return SeoEntityLinksProtocol(records=all_resources)
