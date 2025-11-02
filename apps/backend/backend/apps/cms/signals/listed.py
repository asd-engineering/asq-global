"""
backend.apps.cms.signals.listed
"""

import json

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.cms.stores.protocols import CMSStoriesProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    CMSStoriesProtocol |
    ExtractedLocaleProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _extracted_locale: ExtractedLocaleProtocol
    _stories: CMSStoriesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        stories = self._stories.stories_nl
        if self._extracted_locale.locale == LocaleType.EN:
            stories = self._stories.stories_en

        response = {
            'stories': [],
            'per_page': self._stories.per_page,
            'total': self._stories.total_pages,
        }
        for story in stories:
            if story:
                response['stories'].append(
                    {
                        'story': json.dumps(story),
                    }
                )
        return GraphOutroProtocol(response=response, is_ready=True)
