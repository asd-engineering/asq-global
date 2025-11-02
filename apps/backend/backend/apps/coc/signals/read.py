"""
backend.apps.coc.signals.read
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.coc.extractors.extracted_organisation_address import (
    extract_organisation_address,
)
from backend.apps.coc.stores.protocols import CocDataProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils.requests_mocks import (
    MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
)


class Read(Flowable):
    """
    CocDataProtocol -> ( Read ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _coc_data: CocDataProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        kvk_details = self._coc_data.coc_data.model_dump()
        kvk_number = kvk_details.get('coc')
        kvk_json = kvk_details.get('coc_json')

        address = (
            MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                'formatted_address'
            ]
            if settings.MOCK_KVK_SUGGEST
            else extract_organisation_address(kvk_json)
        )

        last_check_str = str(kvk_details['last_check'])
        kvk_details['last_check'] = last_check_str

        response = web.json_response(
            {
                'raw': kvk_details,
                'address': address,
                'kvk': kvk_number,
                'org': kvk_json,
            },
            status=self.STATUS_CODE,
        )

        return OutroProtocol(response=response, is_ready=True)
