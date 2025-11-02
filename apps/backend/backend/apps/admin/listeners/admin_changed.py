"""
backend.apps.admin.listeners.admin_changed
"""

from typing import Any

import json

from asyncpg.pool import PoolConnectionProxy
from stream_chat import StreamChatAsync

from backend.apps.chat.types import ChatUserRole, ChatType
from backend.apps.event.types import EventNames
from backend.main import logger, settings


async def listen_admin_changed(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> Any:
    """
    Chat update handler. Reacts on two postgres events: `admin_added` and `admin_removed`.
    If new admin user is added or the existing one is removed then this admin user is respectively
    added to all existing support chats or removed from them.

    The handler uses blocking chat client version because the asyncpg connection listener has no async support yet.
    """

    result = None

    if not payload:
        return

    payload_object = json.loads(payload)
    account_id = payload_object.get('account_id')
    chat_user_id = payload_object.get('chat_user_id')
    support_chats = payload_object.get('support_chat_ids', [])

    if not account_id or not chat_user_id:
        return

    try:
        async with StreamChatAsync(
            api_key=settings.STREAM_API_KEY,
            api_secret=settings.STREAM_API_SECRET,
        ) as chat_client:
            if channel == EventNames.ADMIN_ADDED.value:
                # add user details to Chat API
                user_data = {
                    'id': str(chat_user_id),
                    'account_id': str(account_id),
                    'name': ' '.join(
                        [
                            payload_object.get('first_name', ''),
                            payload_object.get('last_name', ''),
                        ]
                    ),
                    'account_role': ChatUserRole.ADMIN.value,
                    'avatar_link': payload_object.get('avatar_image', ''),
                }
                await chat_client.upsert_user(user_data)
                action_method = 'add_members'
            else:
                action_method = 'remove_members'

            for chat in support_chats:
                # get channel object
                channel = chat_client.channel(
                    channel_type=ChatType.SUPPORT.value.lower(),
                    channel_id=chat.get('channel_id'),
                )

                result = await getattr(channel, action_method)(
                    [str(chat_user_id)]
                )
    except Exception as exc:
        logger.warning('Admin changed listeners raised an error')
        logger.warning(exc)

    return result
