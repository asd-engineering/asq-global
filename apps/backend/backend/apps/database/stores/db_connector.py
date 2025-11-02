"""
backend.apps.database.stores.db_connector
"""

from typing import Any, Union

from asyncpg.pool import PoolConnectionProxy
from buildpg.asyncpg import BuildPgPool

from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable


class DBConnector(Flowable):
    """
    ( DBConnector ) -> DBConnectedProtocol
    """

    _connection: Union[BuildPgPool, PoolConnectionProxy]

    def __init__(self, connection, *args: Any, **kwargs: Any) -> None:
        """
        Initialization
        """

        super().__init__(*args, **kwargs)
        self._connection = connection

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return True

    async def output(self) -> DBConnectedProtocol:
        """
        Producing typed output for other step-components
        """

        return DBConnectedProtocol(connection=self._connection)
