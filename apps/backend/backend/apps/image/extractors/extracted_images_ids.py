"""
backend.apps.image.extractors.extracted_images_ids
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.image.extractors.protocols import ExtractedImagesIdsProtocol
from backend.reflow import Flowable


class ExtractedImagesIds(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedImagesIds ) -> ExtractedImagesIdsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedImagesIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        image_ids = []
        images_in_request = request.get('images_ids', [])
        images_in_request_input = request.get('input', {}).get(
            'images_ids', []
        )
        single_image_in_request = request.get('image_id', None)
        single_image_in_request_input = request.get('input', {}).get(
            'image_id', None
        )
        if single_image_in_request:
            image_ids.append(single_image_in_request)
        if single_image_in_request_input:
            image_ids.append(single_image_in_request_input)

        image_ids.extend(images_in_request)
        image_ids.extend(images_in_request_input)
        return ExtractedImagesIdsProtocol(images_ids=image_ids)
