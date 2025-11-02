"""
backend.apps.feature.extractors.extracted_feature_ids_
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedFeatureIds_(Flowable):
    """
    Extracting list of feature_ids from request
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedFeatureIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
            feature_ids = fields.get('feature_ids', [])
        except (TypeError, AttributeError) as exc:
            raise exceptions.RequestDataError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        return ExtractedFeatureIdsProtocol(feature_ids=feature_ids)
