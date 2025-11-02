"""
backend.apps.cms.resources.cms_webhook
"""

from aiohttp import web

from backend.apps.base.protocols import IntroProtocol
from backend.apps.cms.extractors.extracted_cms_webhook_data import (
    ExtractedCMSWebhookData,
)
from backend.apps.cms.signals.read import Read_
from backend.apps.cms.stores.cached_cms_story import CachedCMSStory
from backend.apps.cms.stores.published_cms_story import PublishedCMSStory
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class CMSWebhook:
    """
    Mixin which adds an action to react on the changes in CMS
    """

    @action(
        r'cms/',
        'POST',
        permissions=AllowAny,
    )
    async def get_cms_changes(self, request: web.Request) -> web.Response:
        """
        Receives POST requests from the CMS webhooks.
        """

        intro = IntroProtocol(request)
        outro = await self._cms_changes_flow(request).resolved(intro)

        if outro.is_ready and outro.response is not None:
            return outro.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @staticmethod
    def _cms_changes_flow(request: web.Request) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'extracted_cms_webhook_data': ExtractedCMSWebhookData(),
                    'cached_cms_story': CachedCMSStory(request=request),
                    'published_cms_story': PublishedCMSStory(),
                    'read': Read_(),
                }
            )
            .with_relations(
                {
                    'read': {
                        # cache CMS story
                        'cached_cms_story': [
                            # get published CMS story object in NL and EN languages
                            {
                                'published_cms_story': 'extracted_cms_webhook_data',
                            },
                            'extracted_cms_webhook_data',
                        ]
                    },
                }
            )
        )
