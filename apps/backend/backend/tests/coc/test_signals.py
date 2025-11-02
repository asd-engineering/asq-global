"""
backend.tests.coc.test_signals
"""

import datetime

import pytest

from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.coc.models import CoCModel, CompanyModel
from backend.apps.coc.signals.listed import Listed
from backend.apps.coc.signals.read import Read
from backend.apps.coc.stores.protocols import (
    CocDataProtocol,
    MatchingKvKCompaniesProtocol,
)
from backend.utils.requests_mocks import MOCKED_KVK_PROFILES


@pytest.mark.asyncio
class TestRead:
    @staticmethod
    def _get_specific_coc_data_protocol():
        record = {
            'coc_id': 45,
            'coc': 71620850,
            'coc_json': MOCKED_KVK_PROFILES['71620850'],
            'last_check': datetime.datetime(2019, 10, 30, 10, 43, 46, 693095),
        }
        return CocDataProtocol(coc_data=CoCModel(**record))

    async def test_read(self):
        signal = Read()

        specific_coc_protocol = self._get_specific_coc_data_protocol()
        signal.input(specific_coc_protocol)
        assert signal.is_active()

        result = await signal.output()
        assert isinstance(result, OutroProtocol)
        assert result.is_ready
        assert result.response.status == 200


@pytest.mark.asyncio
class TestListed:
    @staticmethod
    def _get_specific_coc_data_protocol():
        record = {
            'coc_id': 45,
            'coc': 53012321,
            'coc_json': {
                "size": 100,
                "_links": {"self": {"href": "/openkvk?filters"}},
                "_embedded": {
                    "bedrijf": [
                        {
                            "btw": "NL850707353B01",
                            "sbi": [70221],
                            "rsin": "850707353",
                            "type": "Hoofdvestiging",
                            "actief": True,
                            "plaats": "Dordrecht",
                            "straat": "Nijenstein",
                            "vbo_id": "0505010000041603",
                            "locatie": {
                                "lat": "51.7739565986662",
                                "lon": "4.67205473842516",
                            },
                            "pand_id": "0505100000043169",
                            "postcode": "3328ZK",
                            "huisnummer": "65",
                            "updated_at": "2019-08-19",
                            "werknemers": 3,
                            "handelsnaam": "KhanDo",
                            "dossiernummer": "53012321",
                            "datum_oprichting": "2011-06-16",
                            "subdossiernummer": "0000",
                            "vestigingsnummer": "000022899561",
                            "bestaandehandelsnaam": ["KhanDo", "Van DMS"],
                            "naamsamenwerkingsverband": ["Van DMS"],
                        }
                    ]
                },
                "pageCount": 1,
                "totalItemCount": 1,
            },
            'last_check': datetime.datetime(2019, 10, 30, 10, 43, 46, 693095),
        }
        return CocDataProtocol(coc_data=CoCModel(**record))

    async def test_listed(self):
        signal = Listed()

        model = {
            'legal_name': 'ASQ Global B.V.',
            'coc_number': '66716284',
            'vat_number': None,
            'address': 'Amsterdam',
        }

        matching_kvk_companies_protocol = MatchingKvKCompaniesProtocol(
            kvk_companies=[CompanyModel(**model)]
        )
        signal.input(matching_kvk_companies_protocol)
        assert signal.is_active()

        result = await signal.output()
        assert isinstance(result, GraphOutroProtocol)
        assert result.is_ready
        assert result.response
