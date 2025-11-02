"""
backend.apps.feature.extractors.extracted_feature_ids_to_delete
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsToDeleteProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedFeatureIdsToDelete(Flowable):
    """
    IntroProtocol -> (
        ExtractedFeatureIdsToDelete
    ) -> ExtractedFeatureIdsToDeleteProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedFeatureIdsToDeleteProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except (TypeError, AttributeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            feature_ids_to_delete = fields.get('feature_ids_to_delete', [])
            return ExtractedFeatureIdsToDeleteProtocol(
                feature_ids_to_delete=feature_ids_to_delete
            )
