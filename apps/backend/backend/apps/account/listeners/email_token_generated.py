"""
backend.apps.account.listeners.email_token_generated
"""

import json
from typing import Any

import aioredis
from asyncpg.pool import PoolConnectionProxy

from backend.main import settings
from backend.main.logging import logger


async def listen_email_token_generated(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> None:
    """
    Get the generated email token from the payload and save it to Redis under the `email_token` key
    """

    payload_as_dict = json.loads(payload)
    account_id = payload_as_dict.get('account_id')
    generated_token = payload_as_dict.get('email_token')

    if not account_id or not generated_token:
        return

    auth_token_info = {'account_id': account_id}

    try:
        url = f"redis://{settings.REDIS['host']}:{settings.REDIS['port']}/{settings.REDIS['db']}"
        cache = aioredis.from_url(url, encoding='utf-8', decode_responses=True)
        # set the token to Redis
        await cache.set(
            f'email_token:{generated_token}',
            json.dumps(auth_token_info),
        )
        await cache.expire(
            f'email_token:{generated_token}',
            settings.EMAIL_AUTH_TOKEN_LIFETIME,
        )
    except Exception as exc:
        logger.warning(str(exc))
