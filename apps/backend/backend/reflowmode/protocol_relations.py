"""
backend.reflowmode.protocol_relations

The `reflowmode/protocol_relations.py` is a part of ReflowMode.
Transforming the specification of protocol relations to the tree form.
"""

from typing import Any, Dict, List


class ProtocolRelations:
    """
    Relations of protocols in specification and tree forms
    """

    _spec: Dict[str, Any]  # specification of relations of protocols
    _tree: Dict[str, Any]  # result tree of relations of protocols

    def __init__(self, protocol_spec: Dict[str, Any]) -> None:
        """
        Initialization
        """

        if not isinstance(protocol_spec, dict):
            raise NotImplementedError()

        self._spec = protocol_spec
        self._tree = {}

    def as_tree(self) -> Dict[str, Any]:
        """
        Returns relations of protocols in a tree form
        """

        while self._spec:
            protocol = next(iter(self._spec))
            relations = self._spec.pop(protocol)

            self._tree[protocol] = self._branch(relations)

        return self._tree

    def _branch(self, relations) -> List[Any]:
        """
        Transforms the specification of relation of protocols to branch form
        """

        result = []

        for protocol in relations:
            branched_relations = None

            if protocol in self._spec:
                branched_relations = self._branch(self._spec.pop(protocol))
            elif protocol in self._tree:
                branched_relations = self._tree.pop(protocol)

            if branched_relations is not None:
                result.append(
                    {protocol: branched_relations}
                    if branched_relations
                    else protocol
                )

        return result
