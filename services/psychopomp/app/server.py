"""
app.server
"""

import asyncio
import contextlib

import aioredis
import uvicorn
from aiojobs import create_scheduler
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.jobs import EventSender
from app.logger import logger
from app.nats_node.node import NatsNode
from app.routers import chat_webhook, before_message_sent
from app.settings import Environment, settings, ENV

app = FastAPI()
app.include_router(before_message_sent.router)
app.include_router(chat_webhook.router)


@app.on_event('startup')
async def startup():
    """
    On application startup event handler.

    Setup ZMQ and Redis connections, initialize the APScheduler.
    """

    logger.info(
        f'Psychopomp has been started successfully with the {ENV.value} environment'
    )

    # Setup NATS node
    nats = await NatsNode().start()
    app.nats = nats

    # setup Redis connection
    setup_redis()

    # setup APScheduler
    scheduler = await create_scheduler()
    app.scheduler = scheduler

    # spawn background tasks in scheduler
    event_sender = EventSender(app)
    await scheduler.spawn(event_sender.poll())


@app.on_event('shutdown')
async def shutdown_event():
    """
    On application shutdown event handler.

    Close socket connections.
    """

    if hasattr(app, 'nats') and app.nats:
        logger.info('Shutting down NATS node...')
        await app.nats.drain()

    if hasattr(app, 'redis') and app.redis:
        logger.info('Shutting down Redis connection...')
        await app.redis.close()

    if hasattr(app, 'scheduler') and app.scheduler:
        logger.info('Shutting down scheduler...')
        await app.scheduler.close()

    logger.info('Shutting down Psychopomp')


@app.exception_handler(RequestValidationError)
async def exception_handler(request: Request, exc: RequestValidationError):
    logger.error(str(exc))
    return JSONResponse(
        status_code=400,
        content={
            'message': 'Oops! Something went wrong. There goes a rainbow...',
            'error_text': str(exc),
        },
    )


def setup_redis() -> None:
    """
    Setup Redis connection.
    """

    url = f"redis://{settings.REDIS['host']}:{settings.REDIS['port']}/{settings.REDIS['db']}"

    try:
        app.redis = aioredis.from_url(url, encoding='utf-8', decode_responses=True)  # type: ignore
    except Exception as exc:
        logger.critical(exc)


if __name__ == '__main__':
    CONFIG = uvicorn.Config(
        app,
        host=settings.HOST_ADDRESS,
        port=settings.HOST_PORT,
        lifespan='on',
        loop='asyncio',
        log_level='debug',
        use_colors=True,
        workers=settings.HOST_WORKERS_NUMBER,
        reload=ENV == Environment.DEVELOP,
        proxy_headers=ENV == Environment.PRODUCTION,
    )
    SERVER = uvicorn.Server(config=CONFIG)

    LOOP = asyncio.new_event_loop()
    asyncio.set_event_loop(LOOP)

    with contextlib.suppress(asyncio.CancelledError):
        LOOP.run_until_complete(SERVER.serve())
