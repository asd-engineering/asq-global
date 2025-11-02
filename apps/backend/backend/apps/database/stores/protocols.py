"""
backend.apps.database.stores.protocols
"""

from typing import Union, Optional

from asyncpg.pool import PoolConnectionProxy
from buildpg.asyncpg import BuildPgPool
from buildpg.asyncpg import BuildPgConnection
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig


@dataclass(config=ArbitraryValidationConfig)
class DBConnectedProtocol:
    """
    Step-component output data type
    """

    connection: Optional[
        Union[BuildPgPool, PoolConnectionProxy, BuildPgConnection]
    ]
