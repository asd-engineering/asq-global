"""
backend.apps.image.stores.images_storage_service
"""

from imagekitio import ImageKit

from backend.apps.image.stores.protocols import ImagesStorageServiceProtocol
from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class ImagesStorageService(Flowable):
    """
    Step-component for using the Imagekit.io SDK client

    (ImagesStorageService) -> ImagesStorageServiceProtocol
    """

    # States
    _client: ImageKit

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """
        return True

    async def output(self) -> ImagesStorageServiceProtocol:
        """
        Returns the protocol with the ImageKit.io SDK client
        """

        if not hasattr(self, '_client'):
            try:
                self._client = ImageKit(
                    public_key=settings.IMAGEKIT_APIKEY,
                    private_key=settings.IMAGEKIT_APISECRET,
                    url_endpoint='https://media.asq.global/',
                )
            except Exception as exc:
                logger.error(str(exc))
                raise exceptions.FailedServiceCallError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
        return ImagesStorageServiceProtocol(client=self._client)
