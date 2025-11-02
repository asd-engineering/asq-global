"""
backend.utils.blacklist
"""

from typing import Optional, Any, Set

from aiohttp import web


class BlacklistStateMeta(type):
    """
    Metaclass for BlacklistState
    """

    _instance: Optional['BlacklistStateMeta'] = None

    def __call__(self, *args: Any, **kwargs: Any) -> 'BlacklistStateMeta':  # type: ignore # noqa: B902
        if self._instance is None:
            self._instance = super().__call__(*args, **kwargs)
        return self._instance


class BlacklistState(metaclass=BlacklistStateMeta):
    """
    Singleton for blacklist state
    """

    _emails: Set[str]
    _ip_addresses: Set[str]

    def __init__(self) -> None:
        self._emails = set()
        self._ip_addresses = set()

    @property
    def emails(self) -> Set[str]:
        """Getter for `emails` attribute"""

        return self._emails

    @property
    def ip_addresses(self) -> Set[str]:
        """Getter for `ip_addresses` attribute"""

        return self._ip_addresses

    async def populate(self, app: web.Application) -> None:
        """
        Populate singleton with the initial data from the database.
        """

        if conn := app.get('PERSISTENT_DB_CONNECTION'):
            blacklist = await conn.fetch_b(
                """
                select  b.email, b.ip_address
                from    blacklist b;
                """
            )
            for record in blacklist:
                email = record.get('email')
                ip_address = record.get('ip_address')
                if email:
                    self.emails.add(email)
                if ip_address:
                    self.ip_addresses.add(ip_address)
