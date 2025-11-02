"""
backend.apps.qc.stream
"""

import asyncio
import http
from asyncio import StreamReader
from typing import Dict, Union

from aiohttp import web

from backend.main import logger


async def _read_stream(
    stream: StreamReader,
    callback: Dict[str, Union[web.StreamResponse, web.Request]],
):
    max_lines = 600  # Max lines to write to browser
    response: web.StreamResponse = callback['response']
    request: web.Request = callback['request']

    while True:
        max_lines -= 1

        if max_lines < 1:
            break

        # Close when client disconnects transport
        if request.transport.is_closing():
            logger.error('Client disconnected')
            break

        line = await stream.readline()
        if line:
            # Write to browser
            await response.write(line)

            # Simulate delay between data chunks
            await asyncio.sleep(0.01)
        else:
            break


async def _stream_subprocess(
    cmd: str,
    stdout_callback: Dict[str, Union[web.StreamResponse, web.Request]],
    stderr_callback: Dict[str, Union[web.StreamResponse, web.Request]],
):
    """
    Stream subprocess output to browser
    """

    process = await asyncio.create_subprocess_shell(
        cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )

    logger.info(f"Started: {cmd} (pid = {str(process.pid)})")

    try:
        # Create Task objects explicitly from coroutines
        stdout_task = asyncio.create_task(
            _read_stream(process.stdout, stdout_callback)
        )
        stderr_task = asyncio.create_task(
            _read_stream(process.stderr, stderr_callback)
        )
        await asyncio.wait([stdout_task, stderr_task])
    except Exception as exc:
        # Terminate process on all exceptions
        logger.error(f"Terminating {cmd}. Exception: {exc}")
        await process.terminate()

    return await process.wait()


async def stream_shell_response(
    command: str, request: web.Request
) -> web.StreamResponse:
    """
    Stream shell command output to browser
    """

    # text/plain or text/event-stream
    response = web.StreamResponse(
        status=http.HTTPStatus.OK,
        reason='OK',
        headers={
            'Content-Type': 'text/event-stream',
            'Cache-Control': 'no-cache',
        },
    )

    # The StreamResponse is an FSM. Enter it with a call to prepare.
    await response.prepare(request)

    # Stream stdout and stderr
    try:
        await _stream_subprocess(
            cmd=command,
            stdout_callback={'response': response, 'request': request},
            stderr_callback={'response': response, 'request': request},
        )
    except Exception as e:
        logger.error(repr(e))
        raise

    # Write end of stream/file behaviour alike
    # await response.write_eof()

    return response
