"""
backend.apps.label.extractors.extracted_label_id_
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.label.extractors.protocols import ExtractedLabelIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedLabelId_(Flowable):
    """
    IntroProtocol -> ( ExtractedLabelId_ ) -> ExtractedLabelIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedLabelIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            label_id = fields.get('label_id')
            return ExtractedLabelIdProtocol(label_id=label_id)
