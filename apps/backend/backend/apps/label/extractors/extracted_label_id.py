"""
backend.apps.label.extractors.extracted_label_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.label.extractors.protocols import ExtractedLabelIdProtocol
from backend.reflow import Flowable


class ExtractedLabelId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedLabelId ) -> ExtractedLabelIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedLabelIdProtocol:
        """
        Producing strongly typed output for other step-components
        """
        label_id_in_request = self._graph_intro.request.get('label_id')
        label_id_in_input = self._graph_intro.request.get('input', {}).get(
            'label_id'
        )
        label_id = label_id_in_input or label_id_in_request
        return ExtractedLabelIdProtocol(label_id=label_id)
