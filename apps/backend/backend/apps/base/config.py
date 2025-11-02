"""
backend.apps.base.config
"""

from pydantic import ConfigDict


"""
Default Pydantic Dataclass configuration.
Use by @dataclass # @dataclass(config=ArbitraryValidationConfig)
Docs: https://docs.pydantic.dev/latest/api/config/
"""
ArbitraryValidationConfig = ConfigDict(
    arbitrary_types_allowed=True, validate_assignment=False
)
