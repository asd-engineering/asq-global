"""
backend.apps.database.stores.chain_wrapper
"""

import contextlib
import functools
import inspect
from typing import Any, Coroutine, Dict, Optional, Set

import asyncio
from asyncpg.exceptions import InterfaceError
from asyncpg.pool import PoolConnectionProxy
from asyncpg.transaction import Transaction
from buildpg.asyncpg import Pool
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.protocols import GraphIntroProtocol
from backend.main import logger
from backend.utils import exceptions
from backend.utils.graphql_request_context import GraphQLRequestContext
from backend.utils.misc import get_fields

# Gain access to pytest.rollback_db
import sys

if 'pytest' in sys.modules:
    import pytest
else:
    pytest = None


class _ChainWrapper:
    """
    Wrapper for GraphQL resolvers and mutations
    """

    _pool: Optional[Pool] = None
    _read_only: bool
    _resolvers_set: Set[str] = set()
    func: Any

    input_args: Dict[str, Any]
    ctx: GraphQLRequestContext
    info: ResolveInfo

    def __init__(self, func: Any, read_only: bool = False) -> None:
        """
        Decorator initialization
        """

        if not inspect.iscoroutinefunction(func):
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text='The given func is not awaitable',
                error_meta={'func': func.__name__},
            )

        self.func = func
        # Gather resolvers/mutations wrapped with the decorator
        self._resolvers_set.add(func.__name__)
        self._read_only = read_only
        functools.update_wrapper(self, func)

    async def __call__(self, *args, **kwargs) -> Coroutine:  # noqa: C901
        """
        Decorator execution
        """

        parent, self.input_args, self.ctx, self.info = args

        if not all(
            [
                isinstance(self.ctx, GraphQLRequestContext),
                isinstance(self.info, ResolveInfo),
            ]
        ):
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text='Chain wrapper input failed',
                error_meta={'context': self.ctx, 'info': self.info},
            )

        if not self._pool:
            self._pool = self.ctx.app['pool']

        # connection init
        conn = await self._pool.acquire()

        if not parent:
            # get the requested fields set
            requested_fields_set = get_fields(self.info)
            # filter out requested fields that are not wrapped with ChainWrapper
            # to ignore them in the commit/rollback chain
            self.ctx.requested_fields = (
                requested_fields_set & self._resolvers_set
            )

            intro = GraphIntroProtocol(
                request=self.input_args, context=self.ctx
            )
        else:
            req = parent
            req.update(self.input_args)
            intro = GraphIntroProtocol(request=req, context=self.ctx)

        # Put connection and intro objects to kwargs to make them accessible from the resolver
        kwargs['conn'] = conn
        kwargs['intro'] = intro

        tx = await self._start_transaction(conn)

        try:
            if not self.ctx.is_chain_valid:
                raise exceptions.ProcessingError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text='Chain is not ready',
                    error_meta={'is_chain_valid': self.ctx.is_chain_valid},
                )

            result = await self.func(*args, **kwargs)

            if self._read_only:
                with contextlib.suppress(InterfaceError):
                    await asyncio.shield(self._pool.release(conn))

            await self._build_chain(conn, tx)
        except Exception as exc:
            self.ctx.is_chain_valid = False
            logger.error(
                f'Resolver {self.func.__name__} raised an error:',
                exc_info=True,
            )

            if self._read_only:
                with contextlib.suppress(InterfaceError):
                    await asyncio.shield(self._pool.release(conn))
            await self._build_chain(conn, tx)

            raise exc

        return result

    async def _build_chain(
        self, conn: PoolConnectionProxy, tx: Transaction
    ) -> None:
        """
        Build the chain of resolvers.
        Parent resolver is firing first while all the leafs are executed asynchronously.
        The order of the leafs execution is not preserved.
        The last resolver in the chain execution is being determined by comparing the length
        of the requested fields against the chain length.
        When the last resolver in the chain gets executed the whole chain is being
        committed or rolled back depending on the `is_chain_valid` flag of the context.
        """

        chain_element = {'conn': conn, 'tx': tx, 'key': self.func.__name__}
        self.ctx.chain.append(chain_element)

        # rollback if chain is not valid
        if not self.ctx.is_chain_valid:
            await self._bulk_rollback()
            return

        # commit if chain is valid and last resolver succeeded
        len_ctx = len(self.ctx.chain)
        len_req_fields = len(self.ctx.get('requested_fields', []))
        if len_ctx == len_req_fields and self.ctx.is_chain_valid:
            await self._bulk_commit()
            return

    async def _bulk_commit(self) -> None:
        """
        Commit every single transaction in the chain
        """

        for chain_element in self.ctx.chain:
            await self._commit(chain_element)

    async def _start_transaction(
        self, conn: PoolConnectionProxy
    ) -> Optional[Transaction]:
        """
        Start the DB transaction only for resolvers/mutations with `read_only=False` attribute.
        For read-only resolvers return None
        """

        if self._read_only:
            tx = None
        else:
            tx = conn.transaction()
            await asyncio.shield(tx.start())
        return tx

    async def _commit(self, chain_element: Dict[str, Any]) -> None:
        """
        Commit transaction and release connection back to the pool
        """

        tx = chain_element.get('tx')
        conn = chain_element.get('conn')

        with contextlib.suppress(AttributeError, InterfaceError):
            if pytest and pytest.rollback_db:
                await asyncio.shield(tx.rollback())
            else:
                await asyncio.shield(tx.commit())

            await asyncio.shield(self._pool.release(conn))

    async def _bulk_rollback(self):
        """
        Rollback every single transaction in the chain
        """

        for chain_element in self.ctx.chain:
            await self._rollback(chain_element)

    async def _rollback(self, chain_element: Dict[str, Any]) -> None:
        """
        Rollback the transaction and close the connection given.
        """

        tx = chain_element.get('tx')
        conn = chain_element.get('conn')

        with contextlib.suppress(AttributeError, InterfaceError):
            await asyncio.shield(tx.rollback())
            await asyncio.shield(self._pool.release(conn))


def ChainWrapper(func: Any = None, read_only: bool = False):
    """
    Wrapper over class _ChainWrapper to allow deferred calling.
    It is used to allow class decorator parameters providing.
    """

    if func:
        return _ChainWrapper(func)

    def wrapper(func):
        return _ChainWrapper(func, read_only)

    return wrapper
