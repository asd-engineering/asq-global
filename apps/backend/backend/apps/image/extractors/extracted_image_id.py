"""
backend.apps.image.extractors.extracted_image_id
"""

from backend.apps.base.protocols import IntroProtocol, GraphIntroProtocol
from backend.apps.image.extractors.protocols import ExtractedImageIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedImageId_(Flowable):
    """
    IntroProtocol -> ( ExtractedImageId_ ) -> ExtractedImageIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedImageIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if image_id_query_arg := self._intro.request.match_info.get(
            'image_id'
        ):
            image_id = image_id_query_arg
        else:
            try:
                fields = await self._intro.request.json()
                image_id = fields.get('image_id')
            except (AttributeError, TypeError) as exc:
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc

        return ExtractedImageIdProtocol(image_id=image_id)


class ExtractedImageId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedImageId ) -> ExtractedImageIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedImageIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        image_id = (
            request.get('image_id')
            or context.get('image_id')
            or request.get('input', {}).get('image_id')
        )

        return ExtractedImageIdProtocol(image_id=image_id)
