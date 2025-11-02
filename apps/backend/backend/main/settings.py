"""
backend.main.settings
"""

from __future__ import annotations
import json
import os
import pathlib
import re
from typing import Any, Optional

import yaml


def get_env(key: str, default: Any = None, parse_as: Any = None) -> Any:
    """
    Extract the environment variable. If parse_as is set then convert the value
    to the provided type
    """

    environment_key = os.getenv(key)
    var = environment_key if environment_key is not None else default
    if parse_as is not None and var is not None:
        try:
            var = (
                json.loads(var.lower()) if parse_as == bool else parse_as(var)
            )
        except Exception as exc:
            raise TypeError(
                f"Value {var} can't be converted to {str(parse_as)}"
            ) from exc
    return var


def get_postgres_url(config: Config) -> str:
    """
    Generate url for db connection from the config.
    """

    return (
        f'postgresql://'
        f"{config.DATABASE['user']}"
        f":{config.DATABASE['password']}"
        f"@{config.DATABASE['host']}"
        f":{config.DATABASE['port']}"
        f"/{config.DATABASE['database']}"
        f"?sslmode={config.DATABASE['sslmode']}"
    )


class _Settings:
    TEST_MODE = get_env('TEST_MODE', parse_as=bool)
    DEBUG = get_env('DEBUG', parse_as=bool)
    ENVIRONMENT = get_env('ENVIRONMENT')
    ENABLE_TIMING_LOGS = get_env(
        'ENABLE_TIMING_LOGS', parse_as=bool, default='False'
    )
    TRACEBACK_ENABLED = get_env('TRACEBACK_ENABLED', parse_as=bool)

    BACKEND_HOST = get_env('BACKEND_HOST')
    BACKEND_PORT = get_env('BACKEND_PORT')

    SITE_URL = get_env('SITE_URL')
    BACKEND_URL = get_env('BACKEND_URL')

    DATABASE = {
        'drivername': 'postgresql',
        'user': get_env('POSTGRES_USER'),
        'password': get_env('POSTGRES_PASSWORD'),
        'host': get_env('POSTGRES_HOST'),
        'port': get_env('POSTGRES_PORT'),
        'database': get_env('POSTGRES_DB'),
        'username': '',
        'sslmode': get_env('POSTGRES_SSL_MODE'),
        'pool_min': get_env('POSTGRES_POOL_MIN', parse_as=int, default=5),
        'pool_max': get_env('POSTGRES_POOL_MAX', parse_as=int, default=10),
    }

    REDIS = {
        'host': get_env('REDIS_HOST'),
        'port': get_env('REDIS_PORT'),
        'db': get_env('REDIS_DB'),
    }

    LABEL_ID = get_env('LABEL_ID', parse_as=int, default=1)
    DEFAULT_LOCALE = get_env('DEFAULT_LOCALE', default='NL')
    DEFAULT_TIMEZONE = get_env('DEFAULT_TIMEZONE', default='Europe/Amsterdam')

    ACCESS_TOKEN_KEY = get_env('ACCESS_TOKEN_KEY')
    REFRESH_TOKEN_KEY = get_env('REFRESH_TOKEN_KEY')
    AUTH_TOKEN_LIFETIME = get_env('AUTH_TOKEN_LIFETIME', parse_as=int)
    ACCESS_TOKEN_LIFETIME = get_env('ACCESS_TOKEN_LIFETIME', parse_as=int)
    REFRESH_TOKEN_LIFETIME = get_env('REFRESH_TOKEN_LIFETIME', parse_as=int)
    RESEND_AUTH_TOKEN_DELAY = get_env(
        'RESEND_AUTH_TOKEN_DELAY', parse_as=float
    )
    ACCESS_TOKEN_CACHE_PREFIX = get_env('ACCESS_TOKEN_CACHE_PREFIX')
    INVITE_TOKEN_LIFETIME = get_env('INVITE_TOKEN_LIFETIME', parse_as=int)
    EMAIL_AUTH_TOKEN_LIFETIME = get_env(
        'EMAIL_AUTH_TOKEN_LIFETIME', parse_as=int, default=432000
    )  # 5 days
    COUPON_FAILURE_COOLDOWN = get_env(
        'COUPON_FAILURE_COOLDOWN', default=3600
    )  # seconds

    POSTMARK_API_KEY = get_env('POSTMARK_API_KEY')
    POSTMARK_API_URL = get_env('POSTMARK_API_URL')
    DEFAULT_FROM_EMAIL = get_env('DEFAULT_FROM_EMAIL')
    POSTMARK_WEBHOOK_SECRET = get_env('POSTMARK_WEBHOOK_SECRET')

    IMAGEKIT_APIKEY = get_env('IMAGEKIT_APIKEY')
    IMAGEKIT_APISECRET = get_env('IMAGEKIT_APISECRET')
    IMAGEKIT_ENV = get_env('IMAGEKIT_ENV')
    IMAGES_FORMAT = get_env('IMAGES_FORMAT')
    IMAGE_MAX_SIZE = get_env('IMAGE_MAX_SIZE')
    MOCK_IMAGEKIT = get_env('MOCK_IMAGEKIT', parse_as=bool)

    SPRYNGSMS_API_KEY = get_env('SPRYNGSMS_API_KEY')

    KVK_API_URL_V1 = get_env('KVK_API_URL_V1')
    KVK_API_URL_V2 = get_env('KVK_API_URL_V2')
    KVK_PROFILE_RESOURCE_NAME = get_env('KVK_PROFILE_RESOURCE_NAME')
    KVK_SEARCH_RESOURCE_NAME = get_env('KVK_SEARCH_RESOURCE_NAME')
    KVK_SEARCH_TYPES = get_env('KVK_SEARCH_TYPES')
    MOCK_KVK_SUGGEST = get_env('MOCK_KVK_SUGGEST', parse_as=bool)
    KVK_API_USER_KEY = get_env('KVK_API_USER_KEY')

    BLUEM_BASE_URL = get_env('BLUEM_BASE_URL')
    BLUEM_REUEST_FUNCTION = get_env('BLUEM_REUEST_FUNCTION')
    BLUEM_REQUEST_TYPE = get_env('BLUEM_REQUEST_TYPE')
    BLUEM_SENDER_ID = get_env('BLUEM_SENDER_ID')
    BLUEM_ID = get_env('BLUEM_ID')
    BLUEM_ACCESS_TOKEN = get_env('BLUEM_ACCESS_TOKEN')

    MOLLIE_API_KEY = get_env('MOLLIE_API_KEY')

    SMS_SENDER = get_env('SMS_SENDER')

    FACEBOOK_APP_ID = get_env('FACEBOOK_APP_ID')
    FACEBOOK_APP_SECRET = get_env('FACEBOOK_APP_SECRET')

    GOOGLE_APP_ID = get_env('GOOGLE_APP_ID')
    GOOGLE_APP_SECRET = get_env('GOOGLE_APP_SECRET')
    GOOGLE_MAPS_API_KEY = get_env('GOOGLE_MAPS_API_KEY')
    MOCK_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE = get_env(
        'MOCK_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE', parse_as=bool
    )
    MOCK_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE = get_env(
        'MOCK_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE', parse_as=bool
    )
    MOCK_GOOGLE_MAPS_CLIENT_AUTOCOMPLETE_RESPONSE = get_env(
        'MOCK_GOOGLE_MAPS_CLIENT_AUTOCOMPLETE_RESPONSE', parse_as=bool
    )
    GOOGLE_CACHE_EXPIRATION_TIME = get_env(
        'GOOGLE_CACHE_EXPIRATION_TIME', parse_as=int, default=7889400
    )

    LINKEDIN_APP_ID = get_env('LINKEDIN_APP_ID')
    LINKEDIN_APP_SECRET = get_env('LINKEDIN_APP_SECRET')

    LOGGER = {
        'level': get_env('LOGGER_LEVEL'),
        'logger_publisher_socket': get_env('LOGGER_PUBLISHER_SOCKET'),
    }

    DEFAULT_SERVICE_FEE_RATE = get_env(
        'DEFAULT_SERVICE_FEE_RATE', default=10, parse_as=int
    )
    DEFAULT_SERVICE_FEE_VAT_RATE = get_env(
        'DEFAULT_SERVICE_FEE_VAT_RATE', default=21, parse_as=int
    )
    DEFAULT_PAGINATION_START = get_env('DEFAULT_PAGINATION_START', default=1)
    DEFAULT_PAGINATION_END = get_env('DEFAULT_PAGINATION_END', default=100)
    BOOK_BEFORE_MAX_TH = get_env(
        'BOOK_BEFORE_MAX_TH', 4320
    )  # hours (approx. 6 months)
    RESERVATION_DEFAULT_TIME = get_env('RESERVATION_DEFAULT_TIME')
    ORDER_DISPUTE_DEFAULT_TIME = get_env('ORDER_DISPUTE_DEFAULT_TIME')

    SENTRY_DSN = get_env('SENTRY_DSN')

    PRICE_HISTOGRAM_NUM_BINS = get_env('PRICE_HISTOGRAM_NUM_BINS')

    STREAM_API_KEY = get_env('STREAM_API_KEY')
    STREAM_API_SECRET = get_env('STREAM_API_SECRET')
    SYNC_CHAT = get_env('SYNC_CHAT', parse_as=bool)
    CHAT_DISABLED = get_env('CHAT_DISABLED', parse_as=bool)

    PAGINATION_DEFAULT_PAGE_SIZE = get_env('PAGINATION_DEFAULT_PAGE_SIZE')
    SEO_PAGE_PAGINATION_SIZE = get_env('SEO_PAGE_PAGINATION_SIZE')

    SEARCH_DISTANCE = get_env('SEARCH_DISTANCE')

    NATS_HOST = get_env('NATS_HOST')
    NATS_PORT = get_env('NATS_PORT')

    CRONOFY_CLIENT_ID = get_env('CRONOFY_CLIENT_ID')
    CRONOFY_CLIENT_SECRET = get_env('CRONOFY_CLIENT_SECRET')
    CRONOFY_DATA_CENTER = get_env('CRONOFY_DATA_CENTER', 'de')
    CRONOFY_DISABLED = get_env('CRONOFY_DISABLED', parse_as=bool)
    CALENDAR_STATE_SECRET = get_env('CALENDAR_STATE_SECRET')
    CALENDAR_AUTH_REDIRECT_URL = get_env(
        'CALENDAR_AUTH_REDIRECT_URL', default='/bookings/vendor'
    )

    SLACK_NOTIFICATION_ENABLED = get_env(
        'SLACK_NOTIFICATION_ENABLED', parse_as=bool, default='False'
    )
    SLACK_SDK_OAUTH_TOKEN = get_env('SLACK_SDK_OAUTH_TOKEN')
    SLACK_SDK_SIGNING_SECRET = get_env('SLACK_SDK_SIGNING_SECRET')
    SLACK_NOTIFICATIONS_CHANNEL_ID = get_env('SLACK_NOTIFICATIONS_CHANNEL_ID')

    ZAPIER_EVENT_WEBHOOKS = get_env('ZAPIER_EVENT_WEBHOOKS', parse_as=dict)
    MOCK_ZAPIER_RESPONSE = get_env(
        'MOCK_ZAPIER_RESPONSE', parse_as=bool, default='True'
    )

    USER_EVENT_PERMISSION_START_DATES = get_env(
        'USER_EVENT_PERMISSION_START_DATES', parse_as=dict, default={}
    )

    STORYBLOK_API_URL = get_env('STORYBLOK_API_URL')
    STORYBLOK_MANAGEMENT_API_URL = get_env('STORYBLOK_MANAGEMENT_API_URL')
    STORYBLOK_AUTH_TOKEN = get_env('STORYBLOK_AUTH_TOKEN')
    STORYBLOK_AUTH_TOKEN_DRAFT = get_env('STORYBLOK_AUTH_TOKEN_DRAFT')
    STORYBLOK_PERSONAL_AUTH_TOKEN = get_env('STORYBLOK_PERSONAL_AUTH_TOKEN')
    STORYBLOK_SPACE_ID = get_env('STORYBLOK_SPACE_ID')
    STORYBLOK_SHOW_UNPUBLISHED = get_env(
        'STORYBLOK_SHOW_UNPUBLISHED', parse_as=bool, default='False'
    )
    STORYBLOK_WEBHOOK_SECRET = get_env('STORYBLOK_WEBHOOK_SECRET')

    # DeepL
    DEEPL_AUTH_KEY = get_env('DEEPL_AUTH_KEY')
    DEEPL_DISABLED = get_env('DEEPL_DISABLED', parse_as=bool)

    RESERVATIONS_LIMIT = get_env('RESERVATIONS_LIMIT', parse_as=int, default=5)


class Config(_Settings):
    ENV_PLACEHOLDER_PATTERN = re.compile(r'^\$\{([A-Z0-9_]+)\}$')

    def __init__(self, config_file_name: Optional[str] = None) -> None:
        self.set_environment()
        if config_file_name:
            self.load_yaml(config_file_name)

    def set_environment(self) -> None:
        cls = self.__class__

        for item in dir(cls):
            # Skip built-in attrs
            if item.startswith('__'):
                continue

            attr = getattr(cls, item)

            # Skip callables
            if callable(attr):
                continue

            if isinstance(attr, dict):  # Remove None from dict
                attr = {k: v for k, v in attr.items() if v is not None}

            # If not None or an empty dict,
            # set the instance attr to this
            if attr or isinstance(attr, dict):
                self.__setattr__(item, attr)

    def load_yaml(self, config_file_name: str) -> None:
        try:
            with open(config_file_name, 'r') as stream:
                config = yaml.safe_load(stream)
        except yaml.YAMLError as exc:
            print(f'Config file not found: {str(exc)}')
            exit(1)

        config = self._normalize_config(config)

        for key in config:
            if key in self.__dict__:
                if isinstance(config[key], dict):
                    env_attr = getattr(self, key)

                    config[key] = {
                        **config[key],
                        **getattr(self, key),
                    }  # merge dicts, env first, then yaml

                    self.__setattr__(key, config[key])  # update the dict
            else:
                try:
                    if hasattr(self, key):
                        env_attr = getattr(self, key)

                        if env_attr is None and not isinstance(env_attr, dict):
                            self.__setattr__(key, config[key])
                    else:
                        # Set attribute if it only exists in yaml file
                        self.__setattr__(key, config[key])

                except Exception as exc:
                    print(f'Cannot add {key} to settings: {str(exc)}')

    @classmethod
    def _normalize_config(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {k: cls._normalize_config(v) for k, v in value.items()}

        if isinstance(value, list):
            return [cls._normalize_config(item) for item in value]

        if isinstance(value, str):
            trimmed_value = value.strip()
            match = cls.ENV_PLACEHOLDER_PATTERN.match(trimmed_value)
            if match:
                env_value = os.getenv(match.group(1))
                return (
                    cls._normalize_config(env_value)
                    if env_value is not None
                    else None
                )

            lowered = trimmed_value.lower()
            if lowered in ('true', 'false'):
                return lowered == 'true'

        return value


ENV_CONFIG = os.getenv('ENV_CONFIG', 'local')
PROJ_ROOT = pathlib.Path(os.path.abspath(__file__)).parent.parent.parent
CONFIG_FILE_NAME = os.getenv(
    'CONFIG_FILE_NAME', f'{PROJ_ROOT}/config/{ENV_CONFIG}/config.yaml'
)

if os.path.isfile(CONFIG_FILE_NAME):
    settings = Config(CONFIG_FILE_NAME)
else:
    settings = Config()
