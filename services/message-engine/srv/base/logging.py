"""
base.logging
"""

import logging
import sys

from base import settings


LOG_LEVEL = settings.LOG_LEVEL or logging.NOTSET
LOG_FORMAT = '\n %(asctime)s %(name)-18s %(levelname)-8s %(message)s \n'
DATE_FORMAT = '[%d-%m-%Y %H:%M:%S %z]'


def configure_logging(name):
    """
    Configure logger
    """

    main_logger = logging.getLogger(name)
    main_logger.setLevel(LOG_LEVEL)

    # Format
    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    # stdout
    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(LOG_LEVEL)
    stdout_handler.setFormatter(formatter)
    main_logger.addHandler(stdout_handler)

    # File handler
    # file_handler = RotatingFileHandler(
    #     filename=settings.LOG_PATH,
    #     maxBytes=settings.LOG_MAX_BYTES,
    #     backupCount=settings.LOG_BACKUP_COUNT,
    # )
    # file_handler.setLevel(LOG_LEVEL)
    # file_handler.setFormatter(formatter)
    # logger.addHandler(file_handler)

    return main_logger


logger = logging.getLogger(__name__)

if not logger.handlers:
    logger = configure_logging(__name__)
