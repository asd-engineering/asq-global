"""
backend.tests.coc.test_stores
"""

import pytest

from backend.apps.coc.extractors.protocols import (
    ExtractedKvkIdProtocol,
    ExtractedCompanyNameProtocol,
)
from backend.apps.coc.stores.matching_kvk_companies import MatchingKvKCompany
from backend.apps.coc.stores.specific_coc_data import SpecificCocData
from backend.apps.coc.stores.protocols import (
    CocDataProtocol,
    MatchingKvKCompaniesProtocol,
)
from backend.apps.coc.stores.specific_coc_record import SpecificCocRecord
from backend.main import settings
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


@pytest.mark.asyncio
class TestSpecificCocData:
    async def test_specific_coc_data(self, db_protocol_rollback, mock_server):
        settings.MOCK_KVK_SUGGEST = True  # mock KVK response

        store = SpecificCocData()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_kvk_id_protocol = ExtractedKvkIdProtocol(kvk_id='71620850')
        store.input(extracted_kvk_id_protocol)
        assert store.is_active()
        result = await store.output()

        assert isinstance(result, CocDataProtocol)
        assert result.coc_data
        assert result.coc_data.coc == '71620850'


@pytest.mark.asyncio
class TestSpecificCocRecord:
    @pytest.mark.parametrize(
        'valid_kvk,expected_error',
        [
            (False, pytest.raises(NotFoundError)),
            (True, not_raises(Exception)),
        ],
    )
    async def test_specific_coc_record(
        self, db_protocol_rollback, valid_kvk, expected_error
    ):
        conn = db_protocol_rollback.connection

        store = SpecificCocRecord()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        kvk_id = 90000749

        if valid_kvk:
            # insert coc record
            kvk_id = await conn.fetchval(
                """
                insert into coc(coc, coc_json, last_check)
                select 66716284, '{"isLegalPerson": true}'::json, now()
                returning coc.coc;
                """
            )
            assert kvk_id

        extracted_kvk_id_protocol = ExtractedKvkIdProtocol(kvk_id=str(kvk_id))
        store.input(extracted_kvk_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()

            assert isinstance(result, CocDataProtocol)
            assert result.coc_data


@pytest.mark.asyncio
class TestMatchingKvKCompany:
    @pytest.mark.parametrize(
        'is_kvk',
        [True, False],
    )
    async def test_matching_kvk_company(self, mock_server, is_kvk):
        store = MatchingKvKCompany()

        extracted_company_name_protocol = ExtractedCompanyNameProtocol(
            company_name='58462562' if is_kvk else 'ASQ Global'
        )

        store.input(extracted_company_name_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, MatchingKvKCompaniesProtocol)
        assert result.kvk_companies
