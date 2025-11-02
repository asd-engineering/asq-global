"""
app.settings
"""

import os
import pathlib
from distutils.util import strtobool
from enum import Enum
from typing import Any, Optional

import yaml


class Environment(Enum):
    """
    Types of the environment.
    """

    DEVELOP = 'DEVELOP'
    LOCAL = 'LOCAL'
    PRODUCTION = 'PRODUCTION'
    TEST = 'TEST'


try:
    ENV = Environment[os.environ.get('ENV', '')]
except KeyError:
    ENV = Environment.DEVELOP


def get_env(key: str, default: Any = None, parse_as: Any = None) -> Any:
    """
    Extract the environment variable. If parse_as is set then convert the value
    to the provided type
    """

    var = os.environ.get(key) or default
    if parse_as is not None and var is not None:
        try:
            var = bool(strtobool(var)) if parse_as == bool else parse_as(var)
        except Exception as exc:
            raise TypeError(
                f"Value {var} can't be converted to {str(parse_as)}"
            ) from exc
    return var


class _Settings:
    # General settings
    HOST_ADDRESS = get_env('HOST_ADDRESS')
    HOST_PORT = get_env('HOST_PORT', parse_as=int)
    HOST_WORKERS_NUMBER = get_env('HOST_WORKERS_NUMBER', default=1)

    # NATS settings
    NATS_HOST = get_env('NATS_HOST')
    NATS_PORT = get_env('NATS_PORT', parse_as=int)

    # Redis settings
    REDIS = {
        'host': get_env('REDIS_HOST'),
        'port': get_env('REDIS_PORT', 6379),
        'db': get_env('REDIS_DB', 1),
    }
    EMAIL_AUTH_TOKEN_LIFETIME = get_env(
        'EMAIL_AUTH_TOKEN_LIFETIME', parse_as=int, default=432000
    )  # 5 days
    SCORED_CHAT_EVENTS_KEY = get_env(
        'SCORED_CHAT_EVENTS_KEY', default='scored_chat_webhook_events'
    )

    # Logging settings
    LOG_LEVEL = get_env('LOG_LEVEL', parse_as=str)

    # Stream chat settings
    STREAM_CHAT_API_KEY = get_env('STREAM_CHAT_API_KEY', parse_as=str)
    STREAM_CHAT_API_SECRET = get_env('STREAM_CHAT_API_SECRET', parse_as=str)

    # Other
    POLLING_DELAY = get_env('POLLING_DELAY', parse_as=int)
    ZAPIER_WEBHOOK_URL = get_env('ZAPIER_WEBHOOK_URL', parse_as=str)
    MOCK_ZAPIER_ANALYTICS = get_env(
        'MOCK_ZAPIER_ANALYTICS', parse_as=bool, default='True'
    )


class Config(_Settings):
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
                for key, value in config.items():
                    if value in ('true', 'false', 'True', 'False'):
                        config[key] = bool(strtobool(value))

        except yaml.YAMLError as exc:
            print('Config file not found.')
            print(exc)
            exit(1)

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

                except Exception:
                    print(f'Cannot add {key} to configuration.')


ENV_CONFIG = os.getenv('ENV', 'DEVELOP')
PROJ_ROOT = pathlib.Path(os.path.abspath(__file__)).parent.parent
CONFIG_FILE_NAME = os.getenv(
    'CONFIG_FILE_NAME', f'{PROJ_ROOT}/config/{ENV_CONFIG.lower()}/config.yaml'
)


if os.path.isfile(CONFIG_FILE_NAME):
    settings = Config(CONFIG_FILE_NAME)
else:
    settings = Config()
