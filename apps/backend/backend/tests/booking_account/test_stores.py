"""
backend.tests.booking_account.test_stores
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking_account.extractors.protocols import (
    ExtractedBookingPayerDetailsProtocol,
)
from backend.apps.booking_account.stores.created_booking_account import (
    CreatedBookingAccount,
)
from backend.apps.booking_account.stores.created_booking_payer import (
    CreatedBookingPayer,
)
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.booking_account.stores.specific_booking_account import (
    PayerAccountByOrderId,
)
from backend.apps.order.extractors.protocols import ExtractedOrderIdProtocol
from backend.apps.payment.validators.models import PayerInput
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError, RecordCreatingError


@pytest.mark.asyncio
class TestCreateBookingPayer:
    @staticmethod
    async def _existed_email(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        email = await conn.fetchval(
            """
            select email from account limit 1;
            """
        )
        return email

    @staticmethod
    async def _existed_booking_id(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        booking_id = await conn.fetchval(
            """
            select booking_id from booking limit 1;
            """
        )
        return booking_id

    @pytest.mark.parametrize(
        'is_email_exist,is_valid_booking,expected_error',
        [
            (
                True,
                True,
                not_raises(NotFoundError),
            ),
            (
                False,
                True,
                not_raises(RecordCreatingError),
            ),
            (
                True,
                False,
                pytest.raises(RecordCreatingError),
            ),
        ],
    )
    async def test_created_booking_payer(
        self,
        db_protocol_rollback,
        is_email_exist,
        is_valid_booking,
        expected_error,
    ):
        created_payer = CreatedBookingPayer()

        created_payer.input(db_protocol_rollback)
        assert not created_payer.is_active()

        fields = {}
        if is_email_exist and is_valid_booking:
            email = await self._existed_email(db_protocol_rollback)
            booking_id = await self._existed_booking_id(db_protocol_rollback)
            fields = {
                'full_name': 'A A',
                'email': email,
                'booking_id': booking_id,
            }
        elif is_valid_booking:
            booking_id = await self._existed_booking_id(db_protocol_rollback)
            fields = {
                'full_name': 'A A',
                'email': 'a@bbb.com',
                'booking_id': booking_id,
            }
        elif is_email_exist:
            email = await self._existed_email(db_protocol_rollback)
            fields = {'full_name': 'A A', 'email': email, 'booking_id': 999999}

        extracted_payer_protocol = ExtractedBookingPayerDetailsProtocol(
            payer_details=PayerInput.model_validate(fields)
        )
        created_payer.input(extracted_payer_protocol)
        assert created_payer.is_active()
        with expected_error:
            result = await created_payer.output()
            assert isinstance(result, BookingAccountProtocol)
            assert result.payer


@pytest.mark.asyncio
class TestCreateBookingAccount:
    @staticmethod
    async def _get_account(conn):
        account = await conn.fetchrow(
            """
            select * from account order by random() limit 1;
            """
        )
        assert account
        return AccountModel(**account)

    @staticmethod
    async def _get_booking_protocol(conn):
        booking = await conn.fetchrow(
            """
            select      b.*
            from        booking b
            left join   rel_booking_account rba on b.booking_id = rba.booking_id
            and         rba.relation_type != 'booker'::bookingaccountrelationtypes
            order       by random()
            limit       1;
            """
        )
        assert booking
        return BookingProtocol(booking=BookingModel(**booking))

    async def test_created_booking_account(
        self,
        db_protocol_rollback,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn)

        store = CreatedBookingAccount(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        created_booking_protocol = await self._get_booking_protocol(conn)
        store.input(created_booking_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, BookingAccountProtocol)
        assert result.payer is None
        assert result.booker.account_id == req['account'].account_id


@pytest.mark.asyncio
class TestPayerAccountByOrderId:
    @staticmethod
    async def _get_extracted_order_id_protocol(conn, is_valid_order_id):
        if not is_valid_order_id:
            return ExtractedOrderIdProtocol(order_id=999999)

        order_id = await conn.fetchval(
            """
            select  o.order_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'payer'::bookingaccountrelationtypes
            order by random()
            limit    1;
            """
        )
        assert order_id
        return ExtractedOrderIdProtocol(order_id=order_id)

    @pytest.mark.parametrize(
        'is_valid_order_id,expected_error',
        [
            (True, not_raises(Exception)),
            (False, not_raises(Exception)),
        ],
    )
    async def test_payer_account_by_order_id(
        self,
        db_protocol_rollback,
        is_valid_order_id,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = PayerAccountByOrderId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_order_id_protocol = (
            await self._get_extracted_order_id_protocol(
                conn, is_valid_order_id
            )
        )
        store.input(extracted_order_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, BookingAccountProtocol)

            assert result.booker is None
            assert bool(result.payer) == is_valid_order_id
