"""
backend.tests.test_stores
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import (
    AccountProtocol,
    AccountsProtocol,
)
from backend.apps.account.types import UserRoleStates
from backend.apps.admin.stores.all_booking_payouts import AllBookingPayouts
from backend.apps.admin.stores.all_customers import AllCustomers
from backend.apps.admin.stores.all_vendors import AllVendors
from backend.apps.admin.stores.protocols import BookingPayoutsProtocol
from backend.apps.admin.stores.specific_account import SpecificAccount
from backend.apps.admin.stores.user_access_token import (
    VendorAccessToken,
    CustomerAccessToken,
)
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import (
    NotFoundError,
    ApiAccessError,
    JsonBadRequest,
)


@pytest.mark.asyncio
class TestStores:
    @staticmethod
    async def _get_account(conn, is_admin=True):
        account_id = await conn.fetchval(
            """
            select  a.account_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    "role" r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            order by random()
            limit   1;
            """
        )
        assert account_id
        await conn.fetchval(
            """
            update  account
            set     is_admin = $2
            where   account_id = $1
            returning is_admin
            """,
            account_id,
            is_admin,
        )
        account = await conn.fetchrow(
            """
            select  a.*, r.role_type, o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    "role" r on aor.role_id = r.role_id
            join    organisation o on aor.organisation_id = o.organisation_id
            where   a.account_id = $1;
            """,
            account_id,
        )

        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_admin,has_account,expected_error',
        [
            (True, True, not_raises(Exception)),
            (False, True, pytest.raises(ApiAccessError)),
            (False, False, pytest.raises(ApiAccessError)),
        ],
    )
    async def test_all_vendors(
        self, db_protocol_rollback, is_admin, expected_error, has_account
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = (
            await self._get_account(conn, is_admin) if has_account else None
        )

        store = AllVendors(request=req)

        store.input(db_protocol_rollback)
        assert store.is_active()

        await conn.execute(
            """
            with _selected_random_account as (
                select  a.account_id
                from    account a
                join    account_organisation_role r on a.account_id = r.account_id
                order by random()
                limit   1
            )
            update  account a
            set     email = concat('deleted_', a.account_id, '_', a.email)
            ,       phone = null
            from    _selected_random_account sra
            where   a.account_id = sra.account_id;
            """
        )

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountsProtocol)
            assert result.accounts

            assert all(
                account.organisation_name for account in result.accounts
            )
            for account in result.accounts:
                assert 'deleted' not in account.email

    @staticmethod
    async def _get_account_id(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account_id = await conn.fetchval(
                """
                select account_id from account limit 1;
                """
            )
        assert account_id
        return account_id

    @pytest.mark.parametrize(
        'is_account_fake,expected_error',
        [
            (False, not_raises(NotFoundError)),
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_account_output_success(
        self, db_connected_protocol, is_account_fake, expected_error
    ):
        specific_account = SpecificAccount()

        specific_account.input(db_connected_protocol)
        assert not specific_account.is_active()

        account_id = (
            999999
            if is_account_fake
            else await self._get_account_id(db_connected_protocol)
        )

        extracted_account_id_protocol = ExtractedAccountIdProtocol(
            account_id=account_id
        )
        specific_account.input(extracted_account_id_protocol)
        assert specific_account.is_active()

        with expected_error:
            result = await specific_account.output()
            assert isinstance(result, AccountProtocol)
            assert result.account

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('user_is_admin', not_raises(Exception)),
            ('user_is_not_admin', pytest.raises(ApiAccessError)),
            ('account_is_deleted', pytest.raises(ApiAccessError)),
        ],
    )
    async def test_all_customers(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(
            conn, is_admin=test_case == 'user_is_admin'
        )

        store = AllCustomers(request=req)

        store.input(db_protocol_rollback)
        assert store.is_active()

        if test_case == 'account_is_deleted':
            await conn.execute(
                """
                with _selected_random_account as (
                    select  a.account_id
                    from    account a
                    left join account_organisation_role aor on a.account_id = aor.account_id
                    where   aor.account_id is null
                    order by random()
                    limit   1
                )
                update  account a
                set     email = concat('deleted_', a.account_id, '_', a.email)
                ,       phone = null
                from    _selected_random_account sra
                where   a.account_id = sra.account_id;
                """
            )

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountsProtocol)
            assert result.accounts

            assert all(
                not account.organisation_name
                and account.account_state == UserRoleStates.BOOKER
                for account in result.accounts
            )
            for account in result.accounts:
                assert 'deleted' not in account.email


@pytest.mark.asyncio
class TestVendorAccessToken:
    @staticmethod
    async def _get_extracted_account_id_protocol(conn, test_case):
        if test_case == 'no_account_id_provided':
            account_id = None
        elif test_case == 'user_is_not_a_vendor':
            account_id = await conn.fetchval(
                """
                select  a.account_id
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order by random()
                limit   1;
                """
            )
            assert account_id
        else:
            account_id = await conn.fetchval(
                """
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                order by random()
                limit   1;
                """
            )
            assert account_id
        return ExtractedAccountIdProtocol(account_id=account_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'no_account_id_provided',
                pytest.raises(JsonBadRequest),
            ),
            (
                'user_is_not_a_vendor',
                pytest.raises(NotFoundError),
            ),
            (
                'account_is_vendor',
                not_raises(Exception),
            ),
        ],
    )
    async def test_vendor_access_token(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
        mocked_aiohttp_request,
    ):
        conn = db_protocol_rollback.connection

        store = VendorAccessToken(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_account_id_protocol = (
            await self._get_extracted_account_id_protocol(conn, test_case)
        )
        store.input(extracted_account_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)
            assert result.account
            assert result.account.access_token


@pytest.mark.asyncio
class TestCustomerAccessToken:
    @staticmethod
    async def _get_extracted_account_id_protocol(conn, test_case):
        if test_case == 'no_account_id_provided':
            account_id = None
        elif test_case == 'user_is_not_a_customer':
            account_id = await conn.fetchval(
                """
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                order by random()
                limit   1;
                """
            )
            assert account_id
        else:
            account_id = await conn.fetchval(
                """
                select  a.account_id
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                and     a.account_state = 'BOOKER'::accountstates
                order by random()
                limit   1;
                """
            )
            assert account_id
        return ExtractedAccountIdProtocol(account_id=account_id)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'no_account_id_provided',
                pytest.raises(JsonBadRequest),
            ),
            (
                'user_is_not_a_customer',
                pytest.raises(NotFoundError),
            ),
            (
                'account_is_customer',
                not_raises(Exception),
            ),
        ],
    )
    async def test_customer_access_token(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
        mocked_aiohttp_request,
    ):
        conn = db_protocol_rollback.connection

        store = CustomerAccessToken(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_account_id_protocol = (
            await self._get_extracted_account_id_protocol(conn, test_case)
        )
        store.input(extracted_account_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AccountProtocol)
            assert result.account
            assert result.account.access_token


@pytest.mark.asyncio
class TestAllBookingPayouts:
    @staticmethod
    async def _prepare_payouts(conn):
        # get any passed booking ID
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            order by random()
            limit   1;
            """
        )
        assert booking_id

        # make booking PASSED
        await conn.execute(
            """
            update  booking b
            set     booking_status = 'PASSED'::bookingstatuses
            where   b.booking_id = $1;
            """,
            booking_id,
        )

        # update order table
        order = await conn.fetchrow(
            """
            update  "order" o
            set     order_state = 'PAYOUT_PENDING'::orderstates
            from    booking b
            where   o.booking_id = b.booking_id
            and     b.booking_id = $1
            returning o.*;
            """,
            booking_id,
        )
        assert order
        order_id = order['order_id']

        # set organisation IBAN details
        iban = await conn.fetchrow(
            """
            insert into organisation_bank (
                organisation_id
            ,   bank_ascription
            ,   iban
            ,   account_type
            ,   is_joined_account
            ,   country_name
            ,   is_active
            )
            select  o.organisation_id
            ,       'Test Organisation'
            ,       'NL59INGB0748545824'
            ,       'ORGANISATION'
            ,       true
            ,       'Netherlands'
            ,       true
            from    booking b
            join    organisation o on b.organisation_id = o.organisation_id
            where   b.booking_id = $1
            returning *;
            """,
            booking_id,
        )
        assert iban

        # insert payout invoice
        invoice = await conn.fetchrow(
            """
            insert into invoice(invoice_type, order_id)
            select  'PAYOUT'::invoicetypes
            ,       $1
            returning *;
            """,
            order_id,
        )
        assert invoice
        invoice_id = invoice['invoice_id']

        # insert vendor_payout record
        payout = await conn.fetchrow(
            """
            insert into vendor_payout (
                payment_id
            ,   payout_status
            ,   total_paid
            ,   total_payout
            ,   service_fee
            ,   iban_number
            ,   iban_name
            ,   organisation_id
            ,   finance_email
            ,   recipient_name
            ,   invoice_id
            ,   order_id
            )
            select  '93523tywgalf'
            ,       'PENDING'::payoutstatus
            ,       100
            ,       80
            ,       10
            ,       'NL59INGB0748545824'
            ,       'Test Organisation'
            ,       org.organisation_id
            ,       'test@asq.global'
            ,       'Test Organisation'
            ,       $2
            ,       o.order_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            where   b.booking_id = $1
            returning *;
            """,
            booking_id,
            invoice_id,
        )
        assert payout

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('user_is_not_admin', pytest.raises(ApiAccessError)),
            ('user_is_admin_no_bookings', not_raises(Exception)),
            ('user_is_admin', not_raises(Exception)),
        ],
    )
    async def test_all_booking_payouts(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
        mocked_aiohttp_request,
        account_protocol,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'vendor_payout')
        await truncate_table(conn, 'invoice')
        await truncate_table(conn, 'organisation_bank')

        account = account_protocol.account
        req = mocked_aiohttp_request

        if test_case != 'user_is_not_admin':
            account.is_admin = True
        req['account'] = account
        store = AllBookingPayouts(request=req)

        store.input(db_protocol_rollback)
        assert store.is_active()

        if test_case == 'user_is_admin':
            await self._prepare_payouts(conn)

        with expected_error:
            result = await store.output()
            assert isinstance(result, BookingPayoutsProtocol)
            assert bool(result.bookings) == (
                test_case != 'user_is_admin_no_bookings'
            )
