"""
backend.apps.feature.extractors.extracted_feature_ids
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsProtocol,
)
from backend.reflow import Flowable


class ExtractedFeatureIds(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedFeatureIds ) -> ExtractedFeatureIdsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedFeatureIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """
        feature_ids = self._graph_intro.request.get('feature_ids')
        return ExtractedFeatureIdsProtocol(feature_ids=feature_ids)
