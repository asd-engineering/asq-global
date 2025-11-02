"""
backend.apps.image.extractors.extracted_image
"""

import base64
import io

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.image.extractors.protocols import ExtractedImageProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedFeedbackImage(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedFeedbackImage ) -> ExtractedImageProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedImageProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        user_name: str = request.get('user_name')
        image_filename: str = f'{user_name}_feedback.jpg'
        is_avatar_changed = request.get('is_avatar_changed')

        if is_avatar_changed is False:
            return ExtractedImageProtocol(image=None, image_filename='')

        try:
            # base64 encoded image string
            image = request.get('avatar_image')

            if image:
                # extract the image data
                _, encoded = image.split(',', 1)
                decoded = base64.b64decode(encoded)
                image_file = io.BytesIO(decoded)
                image = image_file.read()
        except Exception as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
            ) from exc
        else:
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
