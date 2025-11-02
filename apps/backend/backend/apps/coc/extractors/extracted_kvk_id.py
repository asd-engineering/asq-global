"""
backend.apps.coc.extractors.extracted_kvk_id
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.coc.extractors.protocols import ExtractedKvkIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedKvkId(Flowable):
    """
    IntroProtocol -> ( ExtractedKvkId ) -> ExtractedKvkIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedKvkIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if kvk_id_in_query := self._intro.request.match_info.get('kvk_id'):
            kvk_id = kvk_id_in_query
        else:
            try:
                fields = await self._intro.request.json()
                kvk_id = fields.get('coc', '')
            except AttributeError as exc:
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_text='CoC number is missing',
                ) from exc

        return ExtractedKvkIdProtocol(kvk_id=kvk_id)
