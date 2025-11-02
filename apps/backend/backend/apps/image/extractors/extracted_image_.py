"""
backend.apps.image.extractors.extracted_image_
"""

from pydantic import ValidationError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.image.extractors.protocols import ExtractedImageProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedImage_(Flowable):
    """
    IntroProtocol -> ( ExtractedImage_ ) -> ExtractedImageProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedImageProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.post()
            image_file = fields.get('image')
            image = image_file.file.read()
            image_filename = image_file.filename
        except Exception as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
            ) from exc
        else:
            if not image_file:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'image_filename': image_filename},
                )

            try:
                return ExtractedImageProtocol(
                    image=image, image_filename=image_filename
                )
            except ValidationError as exc:
                raise exceptions.JsonBadRequest(
                    entity=self.__class__.__name__,
                    error_meta={'image_filename': image_filename},
                    error_text=str(exc),
                    error_key='image.not_valid',
                ) from exc
