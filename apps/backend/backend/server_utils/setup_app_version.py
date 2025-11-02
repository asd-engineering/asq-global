"""
backend.server_utils.setup_app_version
"""

import json
from pathlib import Path

from aiohttp import web


def setup_version_info(app: web.Application) -> None:
    """
    Setup application version information.
    """

    version_file_path = str(Path(__file__).parents[2] / 'version.json')

    with open(version_file_path) as json_file:  # type: ignore
        parsed_version_file = json.load(json_file)
        app['version_info'] = parsed_version_file.get('api_version')
