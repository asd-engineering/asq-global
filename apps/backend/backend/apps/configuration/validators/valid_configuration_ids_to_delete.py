"""
backend.apps.configuration.validators.valid_configuration_ids_to_delete
"""

from backend.apps.configuration.extractors.protocols import (
    ExtractedConfigurationIdsToDeleteProtocol,
)
from backend.apps.configuration.validators.protocols import (
    ValidConfigurationIdsToDeleteProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ValidConfigurationIdsToDelete(Flowable):
    """
    ExtractedConfigurationIdsToDeleteProtocol -> (
        ValidConfigurationIdsToDelete
    ) -> ValidConfigurationIdsToDeleteProtocol
    """

    # Inputs
    _extracted_configuration_ids_to_delete: (
        ExtractedConfigurationIdsToDeleteProtocol
    )

    async def output(self) -> ValidConfigurationIdsToDeleteProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            configuration_ids_to_delete := self._extracted_configuration_ids_to_delete.configuration_ids_to_delete
        ):
            return ValidConfigurationIdsToDeleteProtocol(
                configuration_ids_to_delete=configuration_ids_to_delete
            )

        else:
            raise exceptions.RequestDataError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text='Configuration IDs list must not be empty',
                error_meta={
                    'configuration_ids_to_delete': configuration_ids_to_delete
                },
            )
