"""
backend.apps.space.extractors.extracted_space_id_
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSpaceId_(Flowable):
    """
    IntroProtocol -> ( ExtractedSpaceId ) -> ExtractedSpaceIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedSpaceIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if space_id_query_arg := self._intro.request.match_info.get(
            'space_id'
        ):
            space_id = space_id_query_arg
        else:
            try:
                fields = await self._intro.request.json()
                space_id = fields.get('space_id')
            except (AttributeError, TypeError) as exc:
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc

        return ExtractedSpaceIdProtocol(space_id=space_id)
