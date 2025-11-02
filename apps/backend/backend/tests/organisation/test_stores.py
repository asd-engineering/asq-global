"""
backend.tests.organisation.test_stores
"""

import enum

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account.models import AccountModel
from backend.apps.account_organisation.validators.protocols import (
    UniqueOwnershipProtocol,
)
from backend.apps.geo.models import GeoModel
from backend.apps.geo.stores.protocols import SavedPlaceProtocol
from backend.apps.geo.stores.protocols import SavedFinancePlaceProtocol
from backend.apps.organisation.extractors.protocols import (
    ExtractedOrganisationFieldsProtocol,
)
from backend.apps.organisation.stores.updated_organisation import (
    UpdatedOrganisation,
)
from backend.apps.organisation.types import OrganisationTypes
from backend.apps.organisation.stores.created_organisation import (
    CreatedOrganisation,
)
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.organisation.stores.specific_organisation import (
    SpecificOrganisation,
)
from backend.apps.organisation.validators.protocols import (
    ValidOrganisationProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import (
    ApiAccessError,
    ProcessingError,
)


PUBLIC_ORG_JSON = {
    'organisation_name': 'The Gradient',
    'coc': '53012321',
    'vat_number': 'NL 12345678902',
    'vat_rate': 21,
    'is_finance_coc_geo': False,
    'finance_email': 'org@asq.global',
    'finance_place_id': 'ChIJNXLjHWquEmsRF4532QvpIlY',
}
PRIVATE_ORG_JSON = {
    'vat_number': 'NL 12345678902',
    'vat_rate': 21,
    'is_finance_coc_geo': False,
    'place_id': 'ChIJNXLjHWquEmsRF4532QvpIlY',
    'finance_email': 'org@asq.global',
    'finance_place_id': 'ChIJW9PaaRcIxkcRuDOzoPlvMfA',
}


class CreatedOrganisationTestCase(enum.Enum):
    HAPPY_PATH = enum.auto()
    NO_PUBLIC_FLAG_IN_FLOW = enum.auto()
    PRIVATE_ORGANISATION = enum.auto()


@pytest.mark.asyncio
class TestCreatedOrganisation:
    @staticmethod
    async def _get_saved_finance_place_protocol(conn):
        record = await conn.fetchrow(
            """
            select  *
            from    geo
            where   street_number is not null and street is not null
            order   by random()
            limit   1;
            """
        )
        return SavedFinancePlaceProtocol(
            finance_place_geo=GeoModel(**record), is_saved=True, raw_data={}
        )

    @staticmethod
    async def _get_saved_place_protocol(conn):
        record = await conn.fetchrow(
            """
            select  *
            from    geo
            where   street is not null
            and     street_number is not null
            order by random()
            limit 1;
            """
        )
        return SavedPlaceProtocol(
            place_geo=GeoModel(**record), is_saved=True, raw_data={}
        )

    @staticmethod
    def _get_extracted_account_id_protocol():
        return ExtractedAccountIdProtocol(account_id=1)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (CreatedOrganisationTestCase.HAPPY_PATH, not_raises(Exception)),
            (
                CreatedOrganisationTestCase.PRIVATE_ORGANISATION,
                not_raises(Exception),
            ),
            (
                CreatedOrganisationTestCase.NO_PUBLIC_FLAG_IN_FLOW,
                pytest.raises(ProcessingError),
            ),
        ],
    )
    async def test_created_organisation(
        self, db_protocol_rollback, test_case, expected_error
    ):
        conn = db_protocol_rollback.connection

        is_public = True
        if test_case == CreatedOrganisationTestCase.NO_PUBLIC_FLAG_IN_FLOW:
            is_public = None
        elif test_case == CreatedOrganisationTestCase.PRIVATE_ORGANISATION:
            is_public = False

        store = CreatedOrganisation(is_public=is_public)

        saved_finance_place_protocol = (
            await self._get_saved_finance_place_protocol(conn)
        )
        store.input(saved_finance_place_protocol)
        assert not store.is_active()

        saved_place_protocol = await self._get_saved_place_protocol(conn)
        store.input(saved_place_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        fields_protocol = ExtractedOrganisationFieldsProtocol(
            organisation_fields=PUBLIC_ORG_JSON.copy()
        )
        store.input(fields_protocol)
        assert not store.is_active()

        store.input(self._get_extracted_account_id_protocol())
        assert not store.is_active()

        valid_organisation_protocol = ValidOrganisationProtocol(is_valid=True)
        store.input(valid_organisation_protocol)
        assert not store.is_active()

        unique_ownership_protocol = UniqueOwnershipProtocol(is_allowed=True)
        store.input(unique_ownership_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, OrganisationProtocol)
            assert result.organisation
            assert result.organisation.finance_email
            assert (
                result.organisation.organisation_type
                == OrganisationTypes.PUBLIC
            ) == is_public


class UpdatedOrganisationTestCase(enum.Enum):
    HAPPY_PATH_PUBLIC = enum.auto()
    HAPPY_PATH_PRIVATE = enum.auto()
    NO_PUBLIC_FLAG_IN_FLOW = enum.auto()
    USER_IS_NOT_OWNER = enum.auto()
    UPDATE_IS_NOT_ALLOWED = enum.auto()


@pytest.mark.asyncio
class TestUpdatedOrganisation:
    @staticmethod
    async def _get_saved_finance_place_protocol(conn):
        record = await conn.fetchrow(
            """
            select  *
            from    geo
            where   street is not null and street_number is not null
            order   by random()
            limit   1;
            """
        )
        return SavedFinancePlaceProtocol(
            finance_place_geo=GeoModel(**record), is_saved=True, raw_data={}
        )

    @staticmethod
    async def _get_saved_place_protocol(conn):
        record = await conn.fetchrow(
            """
            select * from geo order by random() limit 1;
            """
        )
        return SavedPlaceProtocol(
            place_geo=GeoModel(**record), is_saved=True, raw_data={}
        )

    @staticmethod
    async def _get_account(conn, test_case):
        if test_case != UpdatedOrganisationTestCase.USER_IS_NOT_OWNER:
            account = await conn.fetchrow(
                '''
                select  a.*
                ,       r.role_type
                ,       aor.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                where   r.role_type = 'OWNER'
                and     o.organisation_type = 'PUBLIC'::organisationtypes
                order by random()
                limit   1;
                '''
            )
        else:
            account = await conn.fetchrow(
                """
                with selected_account as (
                    select  a.*
                    ,       r.role_type
                    ,       aor.organisation_id
                    from    account a
                    join    account_organisation_role aor on a.account_id = aor.account_id
                    join    "role" r on aor.role_id = r.role_id
                    where   r.role_type = 'OWNER'
                    limit   1
                ),
                updated_aor as (
                    update account_organisation_role aor
                    set role_id = (select role_id from role where role_type = 'VENUE_MANAGER'::roletype)
                    where aor.organisation_id = (select organisation_id from selected_account)
                    returning *
                )
                select  a.*
                ,       r.role_type
                ,       aor.organisation_id
                from    account a
                join    updated_aor aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
                where   r.role_type = 'VENUE_MANAGER'::roletype;
                """,
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                UpdatedOrganisationTestCase.HAPPY_PATH_PUBLIC,
                not_raises(Exception),
            ),
            (
                UpdatedOrganisationTestCase.HAPPY_PATH_PRIVATE,
                not_raises(Exception),
            ),
            (
                UpdatedOrganisationTestCase.NO_PUBLIC_FLAG_IN_FLOW,
                pytest.raises(ProcessingError),
            ),
            (
                UpdatedOrganisationTestCase.USER_IS_NOT_OWNER,
                pytest.raises(ApiAccessError),
            ),
            (
                UpdatedOrganisationTestCase.UPDATE_IS_NOT_ALLOWED,
                not_raises(Exception),
            ),
        ],
    )
    async def test_updated_organisation(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, test_case)

        is_public = True
        if test_case == UpdatedOrganisationTestCase.HAPPY_PATH_PRIVATE:
            is_public = False
        elif test_case == UpdatedOrganisationTestCase.NO_PUBLIC_FLAG_IN_FLOW:
            is_public = None

        store = UpdatedOrganisation(request=req, is_public=is_public)

        saved_finance_place_protocol = (
            await self._get_saved_finance_place_protocol(conn)
        )
        store.input(saved_finance_place_protocol)
        assert not store.is_active()

        saved_place_protocol = await self._get_saved_place_protocol(conn)
        store.input(saved_place_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        organisation_details = PUBLIC_ORG_JSON.copy()
        extracted_organisation_fields_protocol = (
            ExtractedOrganisationFieldsProtocol(
                organisation_fields=organisation_details
            )
        )
        store.input(extracted_organisation_fields_protocol)
        assert store.is_active()
        organisation_name = PUBLIC_ORG_JSON['organisation_name']

        if test_case == UpdatedOrganisationTestCase.UPDATE_IS_NOT_ALLOWED:
            await conn.execute(
                """
                update  organisation o
                set     is_update_allowed = false
                where   o.organisation_id = $1;
                """,
                req['account'].organisation_id,
            )

        with expected_error:
            result = await store.output()
            assert isinstance(result, OrganisationProtocol)
            assert result.organisation
            assert result.organisation.finance_email
            assert (
                result.organisation.organisation_type
                == OrganisationTypes.PUBLIC
            ) == is_public

            if test_case == UpdatedOrganisationTestCase.UPDATE_IS_NOT_ALLOWED:
                # check the update was not committed
                assert (
                    result.organisation.organisation_name != organisation_name
                )


@pytest.mark.asyncio
class TestSpecificOrganisation:
    @staticmethod
    async def _get_account(conn, test_case):
        if test_case == 'vendor_has_organisation':
            account = await conn.fetchrow(
                """
                select      a.*
                ,           r.role_type
                ,           aor.organisation_id
                from        account a
                join        account_organisation_role aor on a.account_id = aor.account_id
                join        "role" r on aor.role_id = r.role_id
                join        organisation o on aor.organisation_id = o.organisation_id
                left join   booking b on o.organisation_id = b.organisation_id
                where       b.booking_id is null
                order by random()
                limit   1;
                """
            )
        elif test_case in (
            'vendor_has_organisation_with_prospect_booking',
            'vendor_has_organisation_with_normal_bookings',
        ):
            account = await conn.fetchrow(
                """
                select      a.*
                ,           r.role_type
                ,           aor.organisation_id
                from        account a
                join        account_organisation_role aor on a.account_id = aor.account_id
                join        "role" r on aor.role_id = r.role_id
                join        organisation o on aor.organisation_id = o.organisation_id
                join        booking b on o.organisation_id = b.organisation_id
                order by random()
                limit   1;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order   by random()
                limit   1;
                """
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case',
        [
            'vendor_has_organisation',
            'vendor_has_organisation_with_prospect_booking',
            'vendor_has_organisation_with_normal_bookings',
            'vendor_has_no_organisation',
        ],
    )
    async def test_specific_organisation(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('GET', '/')
        req['account'] = await self._get_account(conn, test_case)

        store = SpecificOrganisation(request=req)

        store.input(db_protocol_rollback)
        assert store.is_active()

        if test_case == 'vendor_has_organisation_with_prospect_booking':
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                join    organisation o on b.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                where   a.account_id = $1::int
                limit   1;
                """,
                req['account'].account_id,
            )

            # update one of the vendor bookings and set it to a prospect
            await conn.execute(
                """
                update  booking b
                set     booking_meta = json_build_object(
                            'is_prospect_booking', true
                        )
                where   booking_id = $1::int;
                """,
                booking_id,
            )

            # delete all other vendor bookings
            await conn.execute(
                """
                delete from booking b where booking_id != $1::int;
                """,
                booking_id,
            )

        result = await store.output()
        assert isinstance(result, OrganisationProtocol)
        assert bool(result.organisation) == (
            test_case
            in (
                'vendor_has_organisation',
                'vendor_has_organisation_with_prospect_booking',
                'vendor_has_organisation_with_normal_bookings',
            )
        )

        if test_case in (
            'vendor_has_organisation',
            'vendor_has_organisation_with_prospect_booking',
        ):
            assert result.organisation.is_update_allowed

        if test_case == 'vendor_has_organisation_with_normal_bookings':
            assert not result.organisation.is_update_allowed
            assert result.organisation.organisation_rating
