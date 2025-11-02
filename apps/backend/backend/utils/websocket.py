"""
backend.utils.websocket
"""

from aiohttp import web, WSMsgType
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account.stores.specific_account import SpecificAccountById
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import logger


class WebsocketView:
    async def websocket_handler(
        self, request: web.Request
    ) -> web.WebSocketResponse:
        """
        Handling web socket response.
        """

        ws = web.WebSocketResponse()
        await ws.prepare(request)

        account_id_as_str = request.match_info.get('id', '')
        account_id = int(account_id_as_str) if account_id_as_str else None

        if account_id:
            try:
                async with request.app['pool'].acquire() as conn:
                    account = await self._account_retrieving_flow(
                        conn, account_id
                    )
            except Exception as exc:
                logger.warning(exc)
            else:
                if not account:
                    logger.warning(
                        f'WS connection: account with ID {account_id} is not found'
                    )
                    return ws

                request['account'] = account
                request.app['websockets'].setdefault(account_id, set()).add(ws)
                logger.info(
                    f'Websocket for account ID {account_id} added to app'
                )

        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    data = msg.data
                    if data == 'close':
                        await ws.close()
                    else:
                        await ws.send_json({'detail': 'ok'})
                elif msg.type == WSMsgType.ERROR:
                    logger.warning(ws.exception())
        except Exception as exc:
            logger.warning(f'Websocket {ws} is cancelled. {exc}')
        finally:
            if account_id:
                try:
                    request.app['websockets'][account_id].remove(ws)
                except KeyError:
                    logger.info(
                        f'Websocket for account ID {account_id} was already closed or never opened.'
                    )
            logger.info(f'Websocket for account ID {account_id} is closed')

        return ws

    @staticmethod
    async def _account_retrieving_flow(
        conn: PoolConnectionProxy, account_id: int
    ):
        """
        Constructing sequence of step-components
        """

        db_connected_protocol = DBConnectedProtocol(connection=conn)
        account_id_protocol = ExtractedAccountIdProtocol(account_id=account_id)
        specific_account = SpecificAccountById()
        specific_account.input(db_connected_protocol)
        specific_account.input(account_id_protocol)
        account_protocol = await specific_account.output()
        return account_protocol.account
