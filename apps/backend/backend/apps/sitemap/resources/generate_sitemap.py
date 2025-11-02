"""
backend.apps.sitemap.resources.generate_sitemap
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.sitemap.signals.listed import Listed
from backend.apps.sitemap.stores.all_locations import (
    AllLocationLinks,
    AllSeoEntityLinks,
)
from backend.apps.sitemap.stores.static_pages import AllStaticPages
from backend.apps.sitemap.stores.storyblok_stories import StoryblokStories
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class SitemapListing:
    """
    Get all public resources
    """

    @action(r'sitemap', 'GET', permissions=AllowAny)
    async def sitemap(self, request: web.Request) -> web.Response:
        """
        Generate sitemap public urls
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._generated_sitemap(connection).resolved(intro)
            ),
            request.app['pool'],
        )

        if not outro.is_ready or outro.response is None:
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=f'{self.__class__.__name__} flow is not completed',
            )

        # Otherwise
        return outro.response

    @staticmethod
    def _generated_sitemap(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'all_location_links': AllLocationLinks(),
                    'all_seo_entity_links': AllSeoEntityLinks(),
                    'all_static_pages': AllStaticPages(),
                    'db_connected': DBConnector(connection),
                    'listed': Listed(),
                    'storyblok_stories': StoryblokStories(),
                }
            )
            .with_relations(
                {
                    'listed': [
                        {
                            'all_location_links': 'db_connected',
                            'all_seo_entity_links': 'db_connected',
                        },
                        'all_static_pages',
                        'storyblok_stories',
                    ]
                }
            )
        )
