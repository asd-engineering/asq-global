"""
backend.tests.coc.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.coc.extractors.extracted_kvk_id import ExtractedKvkId
from backend.apps.coc.extractors.extracted_organisation_address import (
    extract_organisation_address,
)
from backend.apps.coc.extractors.protocols import ExtractedKvkIdProtocol
from backend.tests.conftest import not_raises
from backend.utils.requests_mocks import MOCKED_KVK_PROFILES


FULL_ADDRESS = MOCKED_KVK_PROFILES['71620850']['_embedded']['hoofdvestiging'][
    'adressen'
][0]['volledigAdres']
FULL_ADDRESS_2 = MOCKED_KVK_PROFILES['71620850']['_embedded']['eigenaar'][
    'adressen'
][0]['volledigAdres']


@pytest.mark.asyncio
class TestExtractedKvkId:
    @staticmethod
    def _get_coc_intro_protocol(test_case):
        coc_number = '12345678'

        if test_case == 'coc_number_is_integer':
            coc_number = 12345678
        elif test_case == 'not_enough_digits':
            coc_number = 123456
        elif test_case == 'too_many_digits':
            coc_number = 123456789

        req = make_mocked_request(
            'GET', '/', match_info={'kvk_id': coc_number}
        )
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_coc_number', not_raises(Exception)),
            ('coc_number_is_integer', not_raises(Exception)),
            ('not_enough_digits', pytest.raises(ValidationError)),
            ('too_many_digits', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_kvk_id(self, test_case, expected_error):
        extractor = ExtractedKvkId()

        intro_protocol = self._get_coc_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedKvkIdProtocol)
            assert result.kvk_id


@pytest.mark.asyncio
class TestExtractedOrganisationAddress:
    @pytest.mark.parametrize(
        'test_case',
        [
            'has_raw_kvk_json',
            'has_no_kvk_json',
            'has_post_office_address',
            'has_address_in_eigenaar',
        ],
    )
    async def test_extracted_organisation_address(self, test_case):
        kvk_json = MOCKED_KVK_PROFILES['71620850'].copy()

        if test_case == 'has_no_kvk_json':
            kvk_json = {}
        elif test_case == 'has_post_office_address':
            kvk_json['_embedded']['hoofdvestiging']['adressen'].insert(
                # insert postbox address as the first element to check the sorting
                # after the sorting the postbox address must end up in the end of the list
                0,
                {
                    'type': 'corespondadressen',
                    'indAfgeschermd': 'Nee',
                    'volledigAdres': 'Nieuwe Herengracht 1 1018DP Amsterdam',
                    'straatnaam': 'Nieuwe Herengracht',
                    'huisnummer': 1,
                    'huisletter': '',
                    'postcode': '1018DP',
                    'plaats': 'Amsterdam',
                    'land': 'Nederland',
                },
            )
        elif test_case == 'has_address_in_eigenaar':
            kvk_json['_embedded']['eigenaar'] = kvk_json['_embedded'][
                'hoofdvestiging'
            ].copy()
            kvk_json['_embedded'].pop('hoofdvestiging')
            assert not kvk_json['_embedded'].get('hoofdvestiging')

        full_address = extract_organisation_address(kvk_json)

        if test_case in ('has_raw_kvk_json', 'has_post_office_address'):
            assert full_address == FULL_ADDRESS
        elif test_case == 'has_address_in_eigenaar':
            assert full_address == FULL_ADDRESS_2
        else:
            assert not full_address
