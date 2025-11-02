"""
backend.apps.admin.listeners.blacklist_updated
"""

from typing import Any

import json

from asyncpg.pool import PoolConnectionProxy

from backend.utils.blacklist import BlacklistState


async def listen_blacklist_updated(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> Any:
    """
    Blacklist update handler. Reacts on the postgres event: `blacklist_updated`.
    If new email or ip address is added to the blacklist then it is added to the blacklist state.
    """

    if not payload:
        return

    payload_object = json.loads(payload)
    email = payload_object.get('email')
    ip_address = payload_object.get('ip_address')
    blacklist = BlacklistState()

    if email:
        blacklist.emails.add(email)

    if ip_address:
        blacklist.ip_addresses.add(ip_address)


async def listen_blacklist_deleted(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> Any:
    """
    Blacklist update handler. Reacts on the postgres event: `blacklist_deleted`.
    When the email or ip address is removed from the blacklist then it is removed from the blacklist state.
    """

    if not payload:
        return

    payload_object = json.loads(payload)
    email = payload_object.get('email')
    ip_address = payload_object.get('ip_address')
    blacklist = BlacklistState()

    if email:
        try:
            blacklist.emails.remove(email)
        except KeyError:
            pass

    if ip_address:
        try:
            blacklist.ip_addresses.remove(ip_address)
        except KeyError:
            pass
