"""
backend.apps.payment.stores.created_payment_link
"""

from typing import Any, Dict, Optional

from buildpg import funcs, V
from dateutil import parser

from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import AccountModel
from backend.apps.account.types import LocaleType, UserRoleStates
from backend.apps.booking.mixins.booking_calculation import (
    BookingCalculationMixin,
)
from backend.apps.booking_account.types import BookingAccountRelationTypes
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.payment.extractors.protocols import (
    ExtractedPaymentFieldsProtocol,
)
from backend.apps.payment.stores.protocols import (
    PaymentServiceProtocol,
    PaymentInfoProtocol,
)
from backend.apps.payment.stores.protocols import PaymentLinkProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedPaymentLink(
    Flowable, SQLReadingMixin, AccountMixin, BookingCalculationMixin
):
    """
    DBConnectedProtocol |
    PaymentServiceProtocol |
    OrderProtocol |
    ExtractedPaymentFieldsProtocol -> (
        CreatedPaymentLink
    ) -> PaymentLinkProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/booking_account/queries/specific_booking_account.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _payment_fields: ExtractedPaymentFieldsProtocol
    _payment_service: PaymentServiceProtocol
    _specific_order: OrderProtocol

    async def output(self) -> PaymentLinkProtocol:  # noqa: C901
        """
        Producing strongly typed output for other step-components
        """

        request_account: AccountModel = self._request.get('account')
        cache = self._request.app['redis']
        order = self._specific_order.order
        order_id = order.order_id
        redirect_url_prefix = '/'
        is_host = (
            request_account.account_state == UserRoleStates.VENDOR
            if request_account
            else False
        )
        payer_id = None

        if is_host and request_account.locale != LocaleType.NL:
            redirect_url_prefix = f'/{request_account.locale.lower()}/'
        else:
            sql_values = self._prepare_sql_values()

            # user must be redirected to the page with correct language currently set for account
            # get user locale for redirect URL
            try:
                payer_account = await self.run_query(
                    'fetchrow_b', **sql_values
                )
                payer_id = payer_account.get('account_id')
                payer_locale = payer_account.get('locale')
                if payer_locale and payer_locale != LocaleType.NL.value:
                    redirect_url_prefix = f'/{payer_locale.lower()}/'
            except Exception as exc:
                raise exceptions.RecordReadingError(
                    entity=self.__class__.__name__,
                    error_type=exceptions.ErrorTypes.GENERAL,
                    error_meta={'order_id': order_id},
                    error_text=str(exc),
                ) from exc

        redirect_url = (
            f'{settings.SITE_URL}{redirect_url_prefix}bookings/{order.booking_id}'
            f'?payment=true&provider=mollie&afterpay={"true" if is_host else "false"}'
        )

        if not request_account:
            """
            If there is no account in the request, it means the booking is getting paid by another account (payer),
            who is anonymous (not logged in). In this case the redirect URL after the payment looks different.
            Instead of redirecting to the booking details page, the user gets redirected to the homepage with the
            `email_token` in the URL params (to be automatically logged in) and the `redirect_url` URL param which
            contains the booking details page route.
            """
            try:
                redirect_url_email_token = await self.generate_email_token(
                    account_id=payer_id, cache=cache
                )
                redirect_url = (
                    f'{settings.SITE_URL}{redirect_url_prefix}?email_token={redirect_url_email_token}'
                    f'&redirect_url=/bookings/{order.booking_id}?payment=true&provider=mollie&afterpay=false'
                )
            except Exception as exc:
                logger.warning(
                    'Failed to generate email auth token for the booking payer'
                )
                logger.warning(str(exc))

        amount_value = order.order_total
        self.SQL_FILE_PATH: str = (
            'apps/payment/queries/original_order_details.sql'
        )

        sql_values = {
            'booking_id': funcs.cast(order.booking_id, 'int'),
        }

        try:
            original_order_total_paid = await self.run_query(
                'fetchval_b', **sql_values
            )
        except Exception:
            original_order_total_paid = 0

        if is_host:
            amount_value = order.service_fee_total

        if original_order_total_paid:
            # user has to pay only the difference between the new total and original total
            amount_value = self._normal_round(
                order.order_total - float(original_order_total_paid), 2
            )

        payment = self._create_payment(
            amount_value=amount_value,
            redirect_url=redirect_url,
            order_id=order_id,
            booking_id=order.booking_id,
            is_host=is_host,
        )
        expiration_date = parser.parse(payment.expires_at)

        return PaymentLinkProtocol(
            link=payment.checkout_url,
            payment_id=payment.id,
            expiration_date=expiration_date,
            is_created=True,
            redirect_url=redirect_url,
            amount=amount_value,
        )

    def _create_payment(
        self,
        amount_value: float,
        redirect_url: str,
        order_id: int,
        booking_id: int,
        is_host: bool,
    ) -> Any:
        """
        Create a new payment in Mollie
        """

        try:
            payment = self._payment_service.client.payments.create(
                {
                    'amount': {
                        'currency': 'EUR',
                        'value': f'{amount_value:.2f}',
                    },
                    'description': redirect_url,
                    'metadata': {
                        'order_id': order_id,
                        'booking_id': booking_id,
                        'is_afterpay': is_host,
                    },
                    'redirectUrl': redirect_url,
                    'webhookUrl': (
                        f'{settings.BACKEND_URL}/api/payment/status/alter/'
                    ),
                }
            )
        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return payment

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booker_type = BookingAccountRelationTypes.BOOKER.value

        if not self._request.get('account'):
            # payer is anonymous user
            booker_type = BookingAccountRelationTypes.PAYER.value

        where_clause = funcs.AND(
            V('o.order_id')
            == funcs.cast(self._specific_order.order.order_id, 'int'),
            V('rba.relation_type')
            == funcs.cast(booker_type, 'bookingaccountrelationtypes'),
        )

        return {
            'where': where_clause,
        }


class RecreatedPaymentLink(Flowable, SQLReadingMixin):
    """
    PaymentServiceProtocol |
    PaymentInfoProtocol |
    DBConnectedProtocol -> (
        RecreatedPaymentLink
    ) -> PaymentLinkProtocol
    """

    SQL_FILE_PATH = 'apps/payment/queries/updated_payment_deadline.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _payment_info: PaymentInfoProtocol
    _payment_service: PaymentServiceProtocol

    async def output(self) -> PaymentLinkProtocol:
        """
        Producing strongly typed output for other step-components
        """

        payment_info = self._payment_info
        payment_status = payment_info.payment_status

        payment_link = None
        payment_id = None
        redirect_url = None
        expiration_date = None
        is_recreated = False

        amount_value = payment_info.total_paid

        if payment_status == 'canceled':  # Mollie status
            order_id = payment_info.order_id
            booking_id = payment_info.booking_id
            locale = await self._get_user_locale(order_id=order_id)
            redirect_url_prefix = f'/{locale.lower()}/' if locale else '/'

            # ToDo: Reimplement redirect_url to use label settings instead of settings.SITE_URL or input from frontend
            # https://asq.atlassian.net/browse/WM-2505
            redirect_url = (
                f'{settings.SITE_URL}{redirect_url_prefix}bookings/{booking_id}'
                f'?payment=true&provider=mollie&status={payment_status}'
            )

            payment = self._create_new_payment(
                amount_value=amount_value,
                redirect_url=redirect_url,
                order_id=order_id,
                booking_id=booking_id,
            )
            expiration_date = parser.parse(payment.expires_at)
            payment_link = payment.checkout_url
            payment_id = payment.id

            sql_values = self._prepare_sql_values(
                payment_id=payment_id,
                payment_link=payment_link,
                expiration_date=expiration_date,
            )

            try:
                await self.run_query('fetchrow_b', **sql_values)
            except Exception as exc:
                raise exceptions.RecordUpdatingError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                    error_meta={
                        'order_id': order_id,
                        'payment_id': payment.id,
                    },
                ) from exc
            else:
                is_recreated = True

        return PaymentLinkProtocol(
            link=payment_link,
            payment_id=payment_id,
            expiration_date=expiration_date,
            is_created=is_recreated,
            redirect_url=redirect_url,
            amount=amount_value,
        )

    async def _get_user_locale(self, order_id: int) -> Optional[str]:
        """
        Get user locale for redirect URL.
        User must be redirected to the page with correct language.
        """

        try:
            locale = await self._db_connected.connection.fetchval_b(
                """
                select  a.locale
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                join    booking b on rba.booking_id = b.booking_id
                join    "order" o on b.booking_id = o.booking_id
                where   o.order_id = :order_id
                limit   1;
                """,
                order_id=order_id,
            )
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_type=exceptions.ErrorTypes.GENERAL,
                error_meta={'order_id': order_id},
                error_text=str(exc),
            ) from exc
        else:
            return locale

    def _create_new_payment(
        self,
        amount_value: Optional[float],
        redirect_url: str,
        order_id: int,
        booking_id: int,
    ) -> Any:
        """
        Create a new payment in Mollie
        """

        try:
            payment = self._payment_service.client.payments.create(
                {
                    'amount': {
                        'currency': 'EUR',
                        'value': f'{amount_value:.2f}',
                    },
                    'description': redirect_url,
                    'redirectUrl': redirect_url,  # {settings.SITE_URL}/bookings/{booking_id}
                    'webhookUrl': (
                        f'{settings.BACKEND_URL}/api/payment/status/alter/'
                    ),
                    'metadata': {
                        'order_id': order_id,
                        'booking_id': booking_id,
                    },
                }
            )
        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return payment

    def _prepare_sql_values(
        self, payment_id: str, payment_link: str, expiration_date: Any
    ) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        link = funcs.cast(payment_link, 'varchar')
        order_id = funcs.cast(self._payment_info.order_id, 'int')
        payment_id = funcs.cast(payment_id, 'text')
        ts_payment_expiration_dl = funcs.cast(expiration_date, 'timestamptz')

        return {
            'link': link,
            'order_id': order_id,
            'payment_id': payment_id,
            'ts_payment_expiration_dl': ts_payment_expiration_dl,
        }
