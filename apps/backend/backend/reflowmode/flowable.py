"""
backend.reflowmode.flowable

The `reflowmode/flowable.py` is a part of ReflowMode.
The foundation of all step-components.
"""

from dataclasses import is_dataclass
from typing import Any, Dict, Type, get_type_hints

from backend.utils import exceptions


PROTOCOL_SUFFIX = 'Protocol'


class Flowable:
    """
    The base class for all step-components
    """

    _MAP_OF_PROTOCOLS_: Dict[Type, Any]

    def __new__(cls, *args: Any, **kwargs: Any):  # -> 'Flowable': fails type
        """
        Initialization of the map of protocols
        """

        def _is_protocol(type_: Type) -> bool:
            return is_dataclass(type_) and type_.__name__.endswith(
                PROTOCOL_SUFFIX
            )

        if not hasattr(cls, '_MAP_OF_PROTOCOLS_'):
            cls._MAP_OF_PROTOCOLS_ = {
                attr_type: attr_name
                for (attr_name, attr_type) in get_type_hints(cls).items()
                if _is_protocol(attr_type)
            }

        return super().__new__(cls)

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output; can be overridden
        """

        if hasattr(self, '_MAP_OF_PROTOCOLS_') and self._MAP_OF_PROTOCOLS_:
            # Checks all inputs are completed
            return all(
                hasattr(self, attr_name)
                for attr_name in self._MAP_OF_PROTOCOLS_.values()
            )
        # Otherwise
        return False

    def input(self, data: Any) -> None:
        """
        Input of the step-component within available input protocols;
        can be overridden
        """

        if hasattr(self, '_MAP_OF_PROTOCOLS_') and self._MAP_OF_PROTOCOLS_:
            if not is_dataclass(data):
                error = (
                    f'Input for {self.__class__.__name__}: '
                    f'The {type(data)} type is not a dataclass object'
                )
                raise exceptions.ProcessingError(
                    entity=self.__class__.__name__,
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    error_text=error,
                )

            all_protocols = tuple(self._MAP_OF_PROTOCOLS_.keys())
            current_protocol = type(data)

            # Checks for invalid protocols
            if current_protocol not in all_protocols:
                error = f'The {current_protocol} type is not {all_protocols}'
                raise exceptions.ProcessingError(
                    entity=self.__class__.__name__,
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    error_text=error,
                )

            attr_name = self._MAP_OF_PROTOCOLS_.get(current_protocol)
            if isinstance(attr_name, str):
                # Sets data from protocol to one instance attribute
                setattr(self, attr_name, data)

    async def output(self) -> Any:
        """
        Output of the step-component within available output protocol;
        should be overridden
        """

        raise NotImplementedError
