"""
base.settings
"""

import os
from enum import Enum
from enum import auto


class WorkEnv(Enum):
    """
    Types of the work environment
    """

    PERFORMANCE_TESTS = auto()
    DEVELOP = auto()
    PRODUCTION = auto()


try:
    WORK_ENV = WorkEnv[os.environ.get('WORK_ENV', '')]
except KeyError:
    WORK_ENV = WorkEnv.PRODUCTION

SITE_URL = os.environ.get('SITE_URL')

# General node settings
NATS_HOST = os.environ.get('NATS_HOST', '0.0.0.0')  # nosec
NATS_PORT = os.environ.get('NATS_PORT', 4222)


# Email settings
POSTMARK_API_URL = os.environ.get('POSTMARK_API_URL', 'https://api.postmarkapp.com/')
POSTMARK_API_KEY = os.environ.get('POSTMARK_API_KEY', '')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'admin@asq.global')
DEFAULT_ASQ_FINANCE_EMAIL = os.environ.get(
    'DEFAULT_ASQ_FINANCE_EMAIL', 'finance@asq.global'
)
INCLUDE_BCC = os.environ.get('INCLUDE_BCC', 'False')
MAILCATCHER_HOST = os.environ.get('MAILCATCHER_HOST', 'mailcatcher')

# SMS settings
SPRYNGSMS_API_URL = os.environ.get('SPRYNGSMS_API_URL', 'https://rest.spryngsms.com/v1')
SPRYNGSMS_API_KEY = os.environ.get('SPRYNGSMS_API_KEY', '')
SMS_SENDER = os.environ.get('SMS_SENDER', 'We Meet')

# Logging settings
LOG_LEVEL = os.environ.get('LOG_LEVEL')

# Headquarters details
OFFICE_ADDRESS = os.environ.get(
    'OFFICE_ADDRESS', 'Wiltzanghlaan 60, 1061 HC Amsterdam'
)
KVK = os.environ.get('KVK', '71620850')
BTW = os.environ.get('BTW', 'NL858786692B01')
CONTACT_EMAIL = os.environ.get('CONTACT_EMAIL', 'help@asq.global')


def is_develop_env():
    return WORK_ENV == WorkEnv.DEVELOP


def is_production_env():
    return WORK_ENV == WorkEnv.PRODUCTION
