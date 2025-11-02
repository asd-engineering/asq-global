"""
backend.apps.feature.validators.valid_feature_ids
"""

from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsProtocol,
)
from backend.apps.feature.validators.protocols import ValidFeatureIdsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ValidFeatureIds(Flowable):
    """
    Validating feature_ids
    """

    # Inputs
    extracted_feature_ids: ExtractedFeatureIdsProtocol

    async def output(self) -> ValidFeatureIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            valid_feature_ids = [
                int(id_) for id_ in self.extracted_feature_ids.feature_ids
            ]
        except (TypeError, ValueError) as exc:
            raise exceptions.RequestDataError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text='Feature IDs must be of type integer',
            ) from exc

        return ValidFeatureIdsProtocol(feature_ids=valid_feature_ids)
