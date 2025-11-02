"""
backend.apps.cms.signals.read
"""

import http
import json

from aiohttp import web

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.cms.stores.protocols import CMSStoryProtocol
from backend.reflow import Flowable


class Read_(Flowable):
    """
    CMSStoryProtocol -> ( Read_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _story: CMSStoryProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = web.json_response({}, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)


class Read(Flowable):
    """
    CMSStoryProtocol |
    ExtractedLocaleProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _extracted_locale: ExtractedLocaleProtocol
    _story: CMSStoryProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        story = self._story.story_nl
        if self._extracted_locale.locale == LocaleType.EN:
            story = self._story.story_en

        response = {
            'story': json.dumps(story) if story else None,
        }
        return GraphOutroProtocol(response=response, is_ready=True)
