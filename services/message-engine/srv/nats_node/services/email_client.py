"""
nats_node.services.email_client
"""

from typing import Callable

from postmarker.core import PostmarkClient  # type: ignore

from base import settings


class PatchedPostmarkClient(PostmarkClient):
    """
    Patch for core PostmarkClient.
    Default API for calls set as environment variable.
    """

    def call(  # nosec
        self, method, endpoint, token_type='server', data=None, **kwargs
    ) -> Callable:
        if token_type == 'account':  # nosec
            header = 'X-Postmark-Account-Token'
            token = self.account_token
        else:
            header = 'X-Postmark-Server-Token'
            token = self.server_token
        return self._call(  # type: ignore
            method,
            settings.POSTMARK_API_URL,
            endpoint,
            data,
            {header: token},
            **kwargs,
        )


POSTMARK_CLIENT = PatchedPostmarkClient(server_token=settings.POSTMARK_API_KEY)
