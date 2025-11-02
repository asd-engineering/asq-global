"""
backend.tests.organisation.test_validators
"""

import pytest

from backend.apps.organisation.extractors.protocols import (
    ExtractedOrganisationFieldsProtocol,
)
from backend.apps.organisation.models import OrganisationModel
from backend.apps.organisation.types import OrganisationTypes
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.organisation.validators.completed_update_organisation import (
    CompletedUpdateOrganisation,
)
from backend.apps.organisation.validators.protocols import (
    ValidOrganisationProtocol,
)
from backend.apps.organisation.validators.valid_organisation import (
    ValidOrganisation,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import RecordCreatingError

ORGANISATION = {
    'organisation_id': 1,
    'organisation_type': OrganisationTypes.PUBLIC.value,
    'organisation_name': 'Org name',
    'coc': 75224421,
    'coc_geo_id': 1,
    'address': 'Address',
    'vat_number': 'NL858786692B01',
    'vat_rate': 21,
    'is_finance_coc_geo': False,
    'finance_geo_id': 1,
    'finance_address': 'Address',
    'finance_email': 'finance_email@email.com',
    'service_fee': 15,
    'account_id': 1,
    'slug': 'adlhfkahflahfla',
}


@pytest.mark.asyncio
class TestCompletedUpdateOrganisation:
    async def test_completed_update_organisation(self):
        validator = CompletedUpdateOrganisation()

        organisation_protocol = OrganisationProtocol(
            organisation=OrganisationModel.model_validate(ORGANISATION)
        )
        validator.input(organisation_protocol)
        await validator.output()
        assert validator.is_active()

        result = await validator.output()
        assert isinstance(result, OrganisationProtocol)
        assert result.organisation


PUBLIC_ORG_JSON = {
    'organisation_name': 'The Gradient',
    'coc': '53012321',
    'vat_number': 'NL123456789B01',
    'vat_rate': 21,
    'is_finance_coc_geo': False,
    'finance_email': 'org@asq.global',
    'finance_place_id': 'ChIJNXLjHWquEmsRF4532QvpIlY',
}


@pytest.mark.asyncio
class TestValidOrganisation:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ['no_organisation_duplicates', not_raises(Exception)],
            ['organisation_exists', pytest.raises(RecordCreatingError)],
        ],
    )
    async def test_valid_organisation(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        organisation_details = PUBLIC_ORG_JSON.copy()

        validator = ValidOrganisation()

        validator.input(db_protocol_rollback)
        assert not validator.is_active()

        if test_case == 'organisation_exists':
            existing_kvk = await conn.fetchval(
                """
                select  o.coc
                from    organisation o
                order   by random()
                limit   1;
                """
            )
            assert existing_kvk
            organisation_details['coc'] = existing_kvk

        extracted_organisation_fields_protocol = (
            ExtractedOrganisationFieldsProtocol(
                organisation_fields=organisation_details
            )
        )
        validator.input(extracted_organisation_fields_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidOrganisationProtocol)
            assert result.is_valid
