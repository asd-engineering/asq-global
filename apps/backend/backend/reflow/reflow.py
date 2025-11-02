"""
backend.reflow.reflow

The `reflow/reflow.py` is a part of Reflow.

Logical step flows organization and processing.
"""

import inspect
import time
from typing import Any, Dict, List, Union

from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.main import settings, logger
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

    def with_components(self, components: Dict[str, Any]) -> 'Reflow':
        """
        Specifies of step-components
        """

        if isinstance(components, dict):
            self._components = components
        else:
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=f'The {type(components)} type is not a dict',
            )

        return self

    def with_relations(self, relations: MixedRelationsType) -> 'Reflow':
        """
        Specifies of relations between step-components
        """

        if isinstance(relations, (str, dict, list)):
            self._relations = relations
        else:
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=f'The {type(relations)} type is not a str, dict or list',
                error_meta={'relations': self._relations},
            )

        return self

    async def resolved(self, data: Any) -> Any:
        """
        Processes flows of steps-components within specified relations
        """

        start_time = time.time()

        if hasattr(self, '_components') and hasattr(self, '_relations'):
            result = await self._resolved(data)
            end_time = round(time.time() - start_time, 2)

            if settings.ENABLE_TIMING_LOGS:
                if isinstance(data, GraphIntroProtocol):
                    caller_name = inspect.stack()[1].function
                    logger.info(
                        f'Resolution of the GraphQL request `{caller_name}` took {end_time}'
                    )
                elif isinstance(data, IntroProtocol):
                    logger.info(f'Resolution of the {data} took {end_time}')

            return result

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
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
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=f'The {type(self._relations)} type is not a str, dict or list',
                error_meta={'relations': self._relations},
            )

        if len(root_relations) == 1:
            return self._component_result(component_id=root_relations[0])
        # Otherwise
        return [
            self._component_result(component_id=root_relation)
            for root_relation in root_relations
        ]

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
                raise exceptions.ProcessingError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=f'The {type(sub_relations)} type is not a str, dict or list',
                    error_meta={'sub_relations': sub_relations},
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
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=f'The {type(relation)} type is not a str or dict',
                    error_meta={'relation': relation},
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
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=f'The {type(relation)} type is not a str or dict',
                    error_meta={'relation': relation},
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
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=f'The {component_id} component is not defined',
                error_meta={
                    'component_id': component_id,
                    'known_components': self._components,
                },
            )

    async def _receive_output(self, component_id: str) -> Any:
        """
        Processes and retrieves the result of the specified step-component
        """

        if component_id not in self._components:
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=f'The {component_id} component is not defined',
                error_meta={
                    'component_id': component_id,
                    'known_components': self._components,
                },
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
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'The result of the {component_id} component is not ready',
            error_meta={'component_id': component_id},
        )
