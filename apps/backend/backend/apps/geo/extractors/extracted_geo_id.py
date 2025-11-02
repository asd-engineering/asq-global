"""
backend.apps.geo.extractors.extracted_geo_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.geo.extractors.protocols import ExtractedGeoIdProtocol
from backend.reflow import Flowable


class ExtractedGeoId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedGeoId ) -> ExtractedGeoIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedGeoIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        geo_id_in_request = request.get('geo_id') or request.get('coc_geo_id')
        geo_id_in_context = context.get('geo_id') or context.get('coc_geo_id')

        geo_id = geo_id_in_request or geo_id_in_context

        return ExtractedGeoIdProtocol(geo_id=geo_id)
