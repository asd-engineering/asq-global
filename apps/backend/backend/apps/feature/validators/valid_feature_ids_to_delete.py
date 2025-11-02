"""
backend.apps.feature.validators.valid_feature_ids_to_delete
"""

from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsToDeleteProtocol,
)
from backend.apps.feature.validators.protocols import (
    ValidFeatureIdsToDeleteProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ValidFeatureIdsToDelete(Flowable):
    """
    ExtractedFeatureIdsToDeleteProtocol -> (
        ValidFeatureIdsToDelete
    ) -> ValidFeatureIdsToDeleteProtocol
    """

    # Inputs
    _extracted_feature_ids_to_delete: ExtractedFeatureIdsToDeleteProtocol

    async def output(self) -> ValidFeatureIdsToDeleteProtocol:
        """
        Producing strongly typed output for other step-components
        """
        feature_ids_to_delete = (
            self._extracted_feature_ids_to_delete.feature_ids_to_delete
        )

        if not feature_ids_to_delete:
            raise exceptions.RequestDataError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity='feature',
                error_text='Feature IDs list must not be empty',
                error_meta={'feature_ids_to_delete': feature_ids_to_delete},
            )

        return ValidFeatureIdsToDeleteProtocol(
            feature_ids_to_delete=feature_ids_to_delete
        )
