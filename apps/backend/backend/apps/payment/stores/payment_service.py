"""
backend.apps.payment.stores.payment_service
"""

from mollie.api.client import Client as MollieClient

from backend.apps.payment.stores.protocols import PaymentServiceProtocol
from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class PaymentService(Flowable):
    """
    Step-component for using the Mollie SDK client

    ( PaymentService ) -> PaymentServiceProtocol
    """

    # States
    _client: MollieClient

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return True

    async def output(self) -> PaymentServiceProtocol:
        """
        Returns the protocol with the Mollie SDK client
        """

        if not hasattr(self, '_client'):
            try:
                self._client = MollieClient()
                self._client.set_api_key(settings.MOLLIE_API_KEY)
            except Exception as exc:
                logger.error(str(exc))
                raise exceptions.FailedServiceCallError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc

        return PaymentServiceProtocol(client=self._client)
