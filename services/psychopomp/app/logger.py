"""
app.logger
"""

import logging
import sys
from logging import Logger

from coloredlogs import ColoredFormatter

from app.settings import settings


LOG_LEVEL = settings.LOG_LEVEL or logging.NOTSET  # type: ignore
LOG_FORMAT = '\n %(asctime)s %(name)-18s %(levelname)-8s %(message)s \n'
DATE_FORMAT = '[%d-%m-%Y %H:%M:%S %z]'
FIELD_STYLES = {
    'asctime': {'color': 'green'},
    'hostname': {'color': 'magenta'},
    'levelname': {'color': 'black', 'bold': True},
    'name': {'color': 170},
    'programname': {'color': 'cyan'},
}


class LogFormatter(ColoredFormatter):
    def __init__(self) -> None:
        super().__init__(LOG_FORMAT, datefmt=DATE_FORMAT)


def setup_custom_logger(name):
    formatter = ColoredFormatter(
        LOG_FORMAT, datefmt=DATE_FORMAT, field_styles=FIELD_STYLES
    )
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)

    _logger = logging.getLogger(name)
    _logger.setLevel(logging.INFO)
    _logger.addHandler(handler)
    return _logger


def configure_logging(name: str) -> Logger:
    """
    Configure logger
    """

    # Format
    main_logger = logging.getLogger(name)
    main_logger.setLevel(LOG_LEVEL)
    formatter = LogFormatter()

    # stdout
    sh = logging.StreamHandler(sys.stdout)
    sh.setLevel(LOG_LEVEL)
    sh.setFormatter(formatter)
    main_logger.addHandler(sh)

    return main_logger


logger = logging.getLogger(__name__)

if not logger.handlers:
    logger = configure_logging(__name__)
