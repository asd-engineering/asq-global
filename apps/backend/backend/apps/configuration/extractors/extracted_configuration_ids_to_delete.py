"""
backend.apps.configuration.extractors.extracted_configuration_ids_to_delete
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.configuration.extractors.protocols import (
    ExtractedConfigurationIdsToDeleteProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedConfigurationIdsToDelete(Flowable):
    """
    IntroProtocol -> (
        ExtractedConfigurationIdsToDelete
    ) -> ExtractedConfigurationIdsToDeleteProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedConfigurationIdsToDeleteProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
            configuration_ids = fields.get('configuration_ids_to_delete', [])
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        return ExtractedConfigurationIdsToDeleteProtocol(
            configuration_ids_to_delete=configuration_ids
        )
