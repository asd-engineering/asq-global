"""
backend.reflowmode.reflow
The `reflowmode/reflow.py` is a part of ReflowMode.
Organization and processing of flows of logical steps.
"""

from dataclasses import is_dataclass
from typing import Any, Dict, List, Union, Type

from backend.reflowmode.protocol_relations import ProtocolRelations
from backend.reflowmode.flowable import Flowable
from backend.utils import exceptions


OneRelationType = str
TreeRelationsType = Dict[str, Any]
ManyRelationsType = List[Any]
MixedRelationsType = Union[
    OneRelationType, TreeRelationsType, ManyRelationsType
]


class Reflow:
    """
    The primary class for specifying and processing of step-components
    """

    _components: Dict[str, Any]
    _relations: MixedRelationsType

    _results: Dict[str, Any]

    def with_components(self, components: List[Type[Flowable]]) -> 'Reflow':
        """
        Specifies of step-components and computes relations of their protocols
        """
        self._setup_components(components)

        protocol_spec = self._protocol_spec()
        self._relations = ProtocolRelations(protocol_spec).as_tree()

        return self

    async def resolved(self, data: Any) -> Any:
        """
        Processes flows of steps-components within specified relations
        """

        if hasattr(self, '_components') and hasattr(self, '_relations'):
            result = await self._resolved(data)
            return result

        # Otherwise
        raise exceptions.ProcessingError(
            entity=self.__class__.__name__,
            error_type=exceptions.ErrorTypes.SYSTEM,
            error_text='Components and relations are not specified',
        )

    async def _resolved(self, data: Any) -> Any:
        """
        Processes flows of steps-components within specified relations
        """

        self._results = {}

        if isinstance(self._relations, str):
            one_relation = self._relations
            await self._resolve_one_relation(one_relation, data)

            return self._component_result(component_id=one_relation)
        # Otherwise
        if isinstance(self._relations, dict):
            tree_relations = self._relations
            await self._resolve_tree_relations(tree_relations, data)

            root_relations = list(tree_relations)
        elif isinstance(self._relations, list):
            many_relations = self._relations
            await self._resolve_many_relations(many_relations, data)

            root_relations = []
            for relation in many_relations:
                if isinstance(relation, dict):
                    root_relations.extend(list(relation))
                else:
                    root_relations.append(relation)
        else:
            error = (
                f'The {type(self._relations)} type is not a str, dict or list'
            )
            raise exceptions.ProcessingError(
                entity=self.__class__.__name__,
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_text=error,
            )

        if len(root_relations) == 1:
            return self._component_result(component_id=root_relations[0])
        # Otherwise
        return [
            self._component_result(component_id=root_relation)
            for root_relation in root_relations
        ]

    def _setup_components(self, components: List[Type[Flowable]]) -> None:
        """
        Initialization of components by their output protocols
        """

        if not isinstance(components, list):
            raise NotImplementedError()

        self._components = {}

        for component in components:
            component_cls = component.__class__
            output_cls = component_cls.output.__annotations__.get('return')  # type: ignore
            output_protocol = output_cls.__name__

            self._components[output_protocol] = component

    def _protocol_spec(self) -> Dict[str, List[str]]:
        """
        Returns the specification of relations of protocols
        """

        def _is_protocol(type_: Any) -> bool:
            """
            Checks if the specified type is a protocol
            """

            return is_dataclass(type_) and (
                isinstance(type_.__name__, str)
                and type_.__name__.endswith('Protocol')
            )

        protocol_spec: Dict[str, List[str]] = {}

        for output_protocol, component in self._components.items():
            protocol_spec[output_protocol] = []
            component_cls = component.__class__

            for _, attr_type in component_cls.__annotations__.items():
                if _is_protocol(attr_type):
                    input_protocol = attr_type.__name__
                    protocol_spec[output_protocol].append(input_protocol)

        return protocol_spec

    async def _resolve_one_relation(
        self, relation: OneRelationType, data: Any
    ) -> None:
        """
        Processes the one relation within input data
        """

        if relation not in self._results:
            self._send_input(component_id=relation, data=data)
            result = await self._receive_output(component_id=relation)

            self._save_component_result(component_id=relation, result=result)

    async def _resolve_tree_relations(
        self, relations: TreeRelationsType, data: Any
    ) -> None:
        """
        Processes the tree based relations within input data
        """

        for relation, sub_relations in relations.items():
            if isinstance(sub_relations, str):
                await self._resolve_one_relation(
                    relation=sub_relations, data=data
                )
                result = await self._resolved_one_relation_result(
                    component_id=relation, relation=sub_relations
                )
            elif isinstance(sub_relations, dict) and sub_relations:
                await self._resolve_tree_relations(
                    relations=sub_relations, data=data
                )
                result = await self._resolved_tree_relations_result(
                    component_id=relation, relations=sub_relations
                )
            elif isinstance(sub_relations, list) and sub_relations:
                await self._resolve_many_relations(
                    relations=sub_relations, data=data
                )
                result = await self._resolved_many_relations_result(
                    component_id=relation, relations=sub_relations
                )
            else:
                error = (
                    f'The {type(sub_relations)} type is not a '
                    f'str, dict or list'
                )
                raise exceptions.ProcessingError(
                    entity=self.__class__.__name__,
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    error_text=error,
                )

            self._save_component_result(component_id=relation, result=result)

    async def _resolve_many_relations(
        self, relations: ManyRelationsType, data: Any
    ) -> None:
        """
        Processes the list based relations within input data
        """

        for relation in relations:
            if isinstance(relation, str):
                await self._resolve_one_relation(relation, data)
            elif isinstance(relation, dict):
                await self._resolve_tree_relations(relation, data)
            else:
                raise exceptions.ProcessingError(
                    entity=self.__class__.__name__,
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    error_text=f'The {type(relation)} type is not a str or dict',
                )

    async def _resolved_one_relation_result(
        self, component_id: str, relation: OneRelationType
    ) -> Any:
        """
        Retrieves the result of the processing of one relation for the
        specified step-component
        """

        relation_result = self._component_result(component_id=relation)
        self._send_input(component_id, data=relation_result)

        return await self._receive_output(component_id)

    async def _resolved_tree_relations_result(
        self, component_id: str, relations: TreeRelationsType
    ) -> Any:
        """
        Retrieves the result of the processing of tree based relation for the
        specified step-component
        """

        for relation in relations.keys():
            relation_result = self._component_result(component_id=relation)
            self._send_input(component_id, data=relation_result)

        return await self._receive_output(component_id)

    async def _resolved_many_relations_result(
        self, component_id: str, relations: ManyRelationsType
    ) -> Any:
        """
        Retrieves the result of the processing of list based relation for the
        specified step-component
        """

        result = None

        for relation in relations:
            if isinstance(relation, str):
                result = await self._resolved_one_relation_result(
                    component_id=component_id, relation=relation
                )
            elif isinstance(relation, dict):
                result = await self._resolved_tree_relations_result(
                    component_id=component_id, relations=relation
                )
            else:
                raise exceptions.ProcessingError(
                    entity=self.__class__.__name__,
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    error_text=f'The {type(relation)} type is not a str or dict',
                )

        return result

    def _send_input(self, component_id: str, data: Any) -> None:
        """
        Processes and retrieves the result of the specified step-component
        """

        if component_id in self._components:
            self._components[component_id].input(data)
        else:
            raise exceptions.ProcessingError(
                entity=self.__class__.__name__,
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_text=f'The {component_id} component is not defined',
            )

    async def _receive_output(self, component_id: str) -> Any:
        """
        Processes and retrieves the result of the specified step-component
        """

        if component_id not in self._components:
            raise exceptions.ProcessingError(
                entity=self.__class__.__name__,
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_text=f'The {component_id} component is not defined',
            )

        # Otherwise
        if self._components[component_id].is_active():
            return await self._components[component_id].output()
        # Otherwise
        return None

    def _save_component_result(self, component_id: str, result: Any) -> None:
        """
        Save the result of the specified step-component
        """

        self._results[component_id] = result

    def _component_result(self, component_id: str) -> Any:
        """
        Retrieves the saved result of the specified step-component
        """

        if component_id in self._results:
            return self._results[component_id]

        # Otherwise
        raise exceptions.ProcessingError(
            entity=self.__class__.__name__,
            error_type=exceptions.ErrorTypes.SYSTEM,
            error_text=f'The result of the {component_id} component is not ready',
        )
