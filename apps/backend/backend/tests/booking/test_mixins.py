"""
backend.tests.test_mixins
"""

import datetime
import enum

import pytest
from buildpg import Values

from backend.apps.booking.mixins.booking_calculation import (
    BookingCalculationMixin,
    Price,
)
from backend.apps.booking.models import BookingCalculationModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.order_item.types import OrderItemTypes
from backend.apps.order_item.validators.models import OrderItemInputModel
from backend.main import settings
from backend.tests.coupon import COUPON_MOCK

BOOKING_START = datetime.datetime.now().replace(hour=10, minute=0)
FORMAT = '%Y-%m-%d %H:%M'


@pytest.mark.asyncio
class TestBookingCalculationMixin(SQLReadingMixin):
    SQL_FILE_PATH: str = 'apps/booking/queries/booking_calculation.sql'

    @pytest.mark.parametrize(
        'booking_start,booking_end,expected_duration',
        [
            (BOOKING_START, BOOKING_START + datetime.timedelta(hours=1), 1.0),
            (
                BOOKING_START,
                BOOKING_START + datetime.timedelta(minutes=30),
                0.5,
            ),
            (
                BOOKING_START,
                BOOKING_START + datetime.timedelta(hours=3, minutes=30),
                3.5,
            ),
        ],
    )
    async def test_get_booking_duration_in_hours(
        self, booking_start, booking_end, expected_duration
    ):
        mixin = BookingCalculationMixin()

        duration = mixin.get_booking_duration_in_hours(
            booking_start, booking_end
        )
        assert duration == expected_duration

    @pytest.mark.parametrize(
        'is_discount_requested,discount_rate,expected_factor',
        [
            # discount is not requested
            (False, 10, 1),
            # 0% discount
            (True, 0, 1),
            # 10% discount
            (True, 10, 0.9),
            # 15% discount
            (True, 15, 0.85),
            # 50% discount
            (True, 50, 0.5),
            # 100% discount
            (True, 100, 0),
        ],
    )
    async def test_get_discount_factor(
        self, is_discount_requested, discount_rate, expected_factor
    ):
        mixin = BookingCalculationMixin()

        discount_factor = mixin.get_discount_factor(
            is_discount_requested, discount_rate
        )
        assert discount_factor == expected_factor

    async def test_get_prices_namedtuple(self):
        mixin = BookingCalculationMixin()

        short_day_price = 10.0
        half_day_price = 20.0
        day_price = 30.0
        full_day_price = 40.0

        namedtuple = mixin.get_prices_namedtuple(
            short_day_price, half_day_price, day_price, full_day_price
        )
        assert namedtuple == Price(
            short_day_price, half_day_price, day_price, full_day_price
        )

    class CalculatedPriceTestCases(enum.Enum):
        BOOKING_HOURS_1 = enum.auto()
        BOOKING_HOURS_2 = enum.auto()
        BOOKING_HOURS_2_5 = enum.auto()
        BOOKING_HOURS_4 = enum.auto()
        BOOKING_HOURS_5 = enum.auto()
        BOOKING_HOURS_6 = enum.auto()
        BOOKING_HOURS_7_5 = enum.auto()
        BOOKING_HOURS_8 = enum.auto()
        BOOKING_HOURS_9_5 = enum.auto()
        BOOKING_HOURS_11 = enum.auto()
        BOOKING_HOURS_12 = enum.auto()
        BOOKING_HOURS_MORE_THAN_12 = enum.auto()
        BOOKING_HOURS_LESS_THAN_4_BUT_ABOVE_MINIMAL = enum.auto()
        INVALID_SPACE_ID = enum.auto()
        # BOOKING_IS_OFFER = enum.auto()  # TODO: Not needed until offers are implemented

    @pytest.mark.parametrize(
        'test_case',
        [
            CalculatedPriceTestCases.BOOKING_HOURS_1,
            CalculatedPriceTestCases.BOOKING_HOURS_2,
            CalculatedPriceTestCases.BOOKING_HOURS_2_5,
            CalculatedPriceTestCases.BOOKING_HOURS_4,
            CalculatedPriceTestCases.BOOKING_HOURS_5,
            CalculatedPriceTestCases.BOOKING_HOURS_6,
            CalculatedPriceTestCases.BOOKING_HOURS_7_5,
            CalculatedPriceTestCases.BOOKING_HOURS_8,
            CalculatedPriceTestCases.BOOKING_HOURS_9_5,
            CalculatedPriceTestCases.BOOKING_HOURS_11,
            CalculatedPriceTestCases.BOOKING_HOURS_12,
            CalculatedPriceTestCases.BOOKING_HOURS_MORE_THAN_12,
            CalculatedPriceTestCases.BOOKING_HOURS_LESS_THAN_4_BUT_ABOVE_MINIMAL,
            # TODO: Not needed until offers are implemented
            # CalculatedPriceTestCases.BOOKING_IS_OFFER,
        ],
    )
    async def test_calculate_space_price(
        self, db_protocol_rollback, test_case
    ):
        conn = db_protocol_rollback.connection

        mixin = BookingCalculationMixin()

        # get space ID and prices
        space = await conn.fetchrow(
            """
            select  short_day_price
            ,       half_day_price
            ,       day_price
            ,       full_day_price
            from    "space"
            order by random()
            limit 1;
            """
        )
        assert space
        short_day_price = space['short_day_price']
        half_day_price = space['half_day_price']
        day_price = space['day_price']
        full_day_price = space['full_day_price']

        booking_hours = 0
        expected_space_price = 0

        if test_case == self.CalculatedPriceTestCases.BOOKING_HOURS_1:
            booking_hours = 1
            expected_space_price = mixin._normal_round(
                half_day_price / 4 * booking_hours, 2
            )
            expected_space_price = max(expected_space_price, short_day_price)
        elif test_case == self.CalculatedPriceTestCases.BOOKING_HOURS_2:
            booking_hours = 2
            expected_space_price = mixin._normal_round(
                half_day_price / 4 * booking_hours, 2
            )
            expected_space_price = max(expected_space_price, short_day_price)
        elif test_case == self.CalculatedPriceTestCases.BOOKING_HOURS_2_5:
            booking_hours = 2.5
            expected_space_price = mixin._normal_round(
                half_day_price / 4 * booking_hours, 2
            )
            expected_space_price = max(expected_space_price, short_day_price)
        elif test_case == self.CalculatedPriceTestCases.BOOKING_HOURS_4:
            booking_hours = 4
            expected_space_price = half_day_price
        elif test_case in (
            self.CalculatedPriceTestCases.BOOKING_HOURS_5,
            self.CalculatedPriceTestCases.BOOKING_HOURS_6,
        ):
            booking_hours = (
                5
                if test_case == self.CalculatedPriceTestCases.BOOKING_HOURS_5
                else 6
            )
            expected_space_price = mixin._normal_round(
                half_day_price
                + (day_price - half_day_price) / 4 * (booking_hours - 4.0),
                2,
            )
        elif test_case == self.CalculatedPriceTestCases.BOOKING_HOURS_7_5:
            booking_hours = 7.5
            expected_space_price = mixin._normal_round(
                half_day_price
                + (day_price - half_day_price) / 4 * (booking_hours - 4.0),
                2,
            )
        elif test_case == self.CalculatedPriceTestCases.BOOKING_HOURS_8:
            booking_hours = 8
            expected_space_price = day_price
        elif test_case in (
            self.CalculatedPriceTestCases.BOOKING_HOURS_9_5,
            self.CalculatedPriceTestCases.BOOKING_HOURS_11,
        ):
            booking_hours = (
                9.5
                if test_case == self.CalculatedPriceTestCases.BOOKING_HOURS_9_5
                else 11.0
            )
            expected_space_price = mixin._normal_round(
                day_price
                + (full_day_price - day_price) / 4 * (booking_hours - 8.0),
                2,
            )
        elif test_case in (
            self.CalculatedPriceTestCases.BOOKING_HOURS_12,
            self.CalculatedPriceTestCases.BOOKING_HOURS_MORE_THAN_12,
        ):
            booking_hours = (
                12
                if test_case == self.CalculatedPriceTestCases.BOOKING_HOURS_12
                else 15.5
            )
            expected_space_price = full_day_price
        elif (
            test_case
            == self.CalculatedPriceTestCases.BOOKING_HOURS_LESS_THAN_4_BUT_ABOVE_MINIMAL
        ):
            booking_hours = 3.5
            expected_space_price = mixin._normal_round(
                half_day_price / 4 * booking_hours, 2
            )
        # TODO: Not needed until offers are implemented
        # elif test_case == CalculatedPriceTestCases.BOOKING_IS_OFFER:
        #     is_offer = True
        #     expected_space_price = self.space_offer_price

        prices = Price(
            short_day_price, half_day_price, day_price, full_day_price
        )

        space_price = mixin.calculate_space_price(
            duration_in_hours=float(booking_hours), prices=prices
        )
        assert space_price == expected_space_price

    @pytest.mark.parametrize(
        'item_price,quantity,expected_price',
        [
            # quantity is 1
            (100.0, 1, 100.0),
            # quantity is 2
            (100.0, 2, 200.0),
            # quantity is 10
            (100.0, 10, 1000.0),
        ],
    )
    async def test_apply_quantity_multipliers(
        self, item_price, quantity, expected_price
    ):
        mixin = BookingCalculationMixin()

        details = {
            'order_items': [
                {
                    'quantity': quantity,
                    'order_item_price_service_fee_excluded': item_price,
                }
            ]
        }

        details = mixin.apply_quantity_multipliers(details)
        assert details['order_items'][0]['quantity'] == quantity
        assert (
            details['order_items'][0]['order_item_price_service_fee_excluded']
            == item_price * quantity
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'no_discount',
            'discount_is_10_percent',
            'discount_is_50_percent',
            'discount_is_100_percent',
            'general_coupon_applied',
        ],
    )
    async def test_apply_discounts(
        self,
        test_case,
    ):
        mixin = BookingCalculationMixin()
        discount_factor = 1
        space_price = 100.0
        configuration_price = 10.0
        expected_space_price = 100.0
        expected_configuration_price = 10.0
        coupon = None

        if test_case == 'discount_is_10_percent':
            discount_factor = 0.9
            expected_space_price = 90.0
            expected_configuration_price = 9.0
        elif test_case == 'discount_is_50_percent':
            discount_factor = 0.5
            expected_space_price = 50.0
            expected_configuration_price = 5.0
        elif test_case == 'discount_is_100_percent':
            discount_factor = 0
            expected_space_price = 0.0
            expected_configuration_price = 0.0
        elif test_case == 'general_coupon_applied':
            coupon = COUPON_MOCK.copy()
            coupon['space_id'] = None
            coupon['venue_id'] = None

        details = {
            'discount': 0.0,
            'space_price_service_fee_excluded': space_price,
            'configuration_price_service_fee_excluded': configuration_price,
        }
        details = mixin.apply_discounts(details, discount_factor, coupon)
        assert details['space_price_with_discount'] == expected_space_price
        assert (
            details['space_price_discount']
            == space_price - expected_space_price
        )
        assert (
            details['configuration_price_with_discount']
            == expected_configuration_price
        )
        assert (
            details['configuration_price_discount']
            == configuration_price - expected_configuration_price
        )
        assert (
            details['discount']
            == details['space_price_discount']
            + details['configuration_price_discount']
        )
        if test_case in ('general_coupon_applied', 'no_discount'):
            assert not details['discount']
        else:
            assert details['discount']

    @pytest.mark.parametrize(
        'test_case',
        [
            'no_discount',
            '5_percent_coupon_applied',
            'general_coupon_applied',
            'general_coupon_discount_exceeds_the_default_service_fee',
        ],
    )
    async def test_add_service_fees(
        self,
        test_case,
    ):
        mixin = BookingCalculationMixin()
        coupon = None
        space_price_fee_excl = 100.0
        configuration_price_fee_excl = 10.0
        service_price_fee_excl = 10.0
        discount_amount = 0.0
        service_fee_rate = 15

        if test_case == 'general_coupon_applied':
            coupon = COUPON_MOCK.copy()
            coupon['space_id'] = None
            coupon['venue_id'] = None
            coupon['discount_percentage'] = 15
        elif (
            test_case
            == 'general_coupon_discount_exceeds_the_default_service_fee'
        ):
            coupon = COUPON_MOCK.copy()
            coupon['space_id'] = None
            coupon['venue_id'] = None
            coupon['discount_percentage'] = 50

        details = {
            'service_fee_rate': service_fee_rate,
            'space_price_service_fee_excluded': space_price_fee_excl,
            'space_price_with_discount': space_price_fee_excl,
            'configuration_price_service_fee_excluded': configuration_price_fee_excl,
            'configuration_price_with_discount': configuration_price_fee_excl,
            'order_items': [
                {
                    'order_item_price_service_fee_excluded': service_price_fee_excl,
                }
            ],
            'discount': discount_amount,
        }

        details = mixin.add_service_fees(details, coupon)
        if test_case in (
            'general_coupon_applied',
            'general_coupon_discount_exceeds_the_default_service_fee',
        ):
            assert not details['space_price_service_fee']
            assert not details['space_price_with_discount_service_fee']
            assert not details['configuration_price_service_fee']
            assert not details['configuration_price_with_discount_service_fee']
            assert not details['order_items'][0]['service_fee']
        else:
            assert details['space_price_service_fee'] == (
                mixin._normal_round(
                    space_price_fee_excl * service_fee_rate / 100, 2
                )
            )
            assert details['space_price_with_discount_service_fee'] == (
                mixin._normal_round(
                    space_price_fee_excl * service_fee_rate / 100, 2
                )
            )
            assert details['configuration_price_service_fee'] == (
                mixin._normal_round(
                    configuration_price_fee_excl * service_fee_rate / 100, 2
                )
            )
            assert details[
                'configuration_price_with_discount_service_fee'
            ] == (
                mixin._normal_round(
                    configuration_price_fee_excl * service_fee_rate / 100, 2
                )
            )
            assert details['order_items'][0]['service_fee'] == (
                mixin._normal_round(
                    service_price_fee_excl * service_fee_rate / 100, 2
                )
            )
        if test_case in ('no_discount', '5_percent_coupon_applied'):
            assert not details['discount']
        else:
            assert details['discount']

    async def test_get_service_fee_total(self):
        mixin = BookingCalculationMixin()

        details = {
            'space_price_with_discount_service_fee': 100.0,
            'configuration_price_with_discount_service_fee': 100.0,
            'order_items': [
                {
                    'service_fee': 100.0,
                }
            ],
        }

        details = mixin.get_service_fee_total(details)
        assert details['service_fee_total'] == 300.0

    @pytest.mark.parametrize(
        'organisation_vat_rate,service_vat_rate',
        [
            # service VAT is 21, organisation VAT is 21
            (21, 21),
            # service VAT is 9, organisation VAT is 21
            (21, 9),
            # service VAT is 21, organisation VAT is 9
            (9, 21),
            # service VAT is 9, organisation VAT is 9
            (9, 9),
            # service VAT is 9, organisation VAT is 9
            (9, 9),
            # service VAT is 21, organisation VAT is exempt
            (0, 21),
            # service VAT is 9, organisation VAT is exempt
            (0, 9),
            # service VAT is exempt, organisation VAT is exempt
            (0, 0),
        ],
    )
    async def test_add_vats(self, organisation_vat_rate, service_vat_rate):
        mixin = BookingCalculationMixin()

        space_price = 100.0
        space_price_service_fee = 10.0
        configuration_price = 100.0
        configuration_price_service_fee = 10.0
        service_price = 10.0

        details = {
            'vat_rate': organisation_vat_rate,
            'space_price_with_discount': space_price,
            'space_price_with_discount_service_fee': space_price_service_fee,
            'configuration_price_with_discount': configuration_price,
            'configuration_price_with_discount_service_fee': configuration_price_service_fee,
            'order_items': [
                {
                    'order_item_price_service_fee_excluded': service_price,
                    'vat_rate': service_vat_rate,
                    'service_fee': 10.0,
                }
            ],
        }

        details = mixin.add_vats(details)
        assert details['space_price_vat'] == (
            mixin._normal_round(space_price * organisation_vat_rate / 100, 2)
        )
        assert details['space_price_service_fee_vat'] == (
            mixin._normal_round(
                space_price_service_fee
                * settings.DEFAULT_SERVICE_FEE_VAT_RATE
                / 100,
                2,
            )
        )
        assert details['configuration_price_vat'] == (
            mixin._normal_round(
                configuration_price * organisation_vat_rate / 100, 2
            )
        )
        assert details['configuration_price_service_fee_vat'] == (
            mixin._normal_round(
                configuration_price_service_fee
                * settings.DEFAULT_SERVICE_FEE_VAT_RATE
                / 100,
                2,
            )
        )
        assert details['order_items'][0]['vat'] == (
            mixin._normal_round(service_price * service_vat_rate / 100, 2)
        )
        assert details['order_items'][0]['service_fee_vat'] == (
            mixin._normal_round(
                details['order_items'][0]['service_fee'] * 21 / 100, 2
            )
        )

        if organisation_vat_rate == 21 and service_vat_rate == 21:
            assert details['vat_21'] == mixin._normal_round(
                sum(
                    [
                        details['space_price_vat'],
                        details['space_price_service_fee_vat'],
                        details['configuration_price_vat'],
                        details['configuration_price_service_fee_vat'],
                        sum(
                            sum([item['vat'], item['service_fee_vat']])
                            for item in details['order_items']
                        ),
                    ]
                ),
                2,
            )
            assert details['vat_9'] == 0
        elif organisation_vat_rate == 21 and service_vat_rate == 9:
            assert details['vat_21'] == mixin._normal_round(
                sum(
                    [
                        details['space_price_vat'],
                        details['space_price_service_fee_vat'],
                        details['configuration_price_vat'],
                        details['configuration_price_service_fee_vat'],
                        sum(
                            item['service_fee_vat']
                            for item in details['order_items']
                        ),
                    ]
                ),
                2,
            )

            assert details['vat_9'] == mixin._normal_round(
                sum(item['vat'] for item in details['order_items']), 2
            )
        elif organisation_vat_rate == 9 and service_vat_rate == 21:
            assert details['vat_21'] == mixin._normal_round(
                sum(
                    [
                        sum(
                            item['service_fee_vat']
                            for item in details['order_items']
                        ),
                        sum(item['vat'] for item in details['order_items']),
                        details['space_price_service_fee_vat'],
                        details['configuration_price_service_fee_vat'],
                    ]
                ),
                2,
            )

            assert details['vat_9'] == mixin._normal_round(
                sum(
                    [
                        details['space_price_vat'],
                        details['configuration_price_vat'],
                    ]
                ),
                2,
            )
        elif organisation_vat_rate == 9 and service_vat_rate == 9:
            assert details['vat_21'] == mixin._normal_round(
                sum(
                    [
                        sum(
                            item['service_fee_vat']
                            for item in details['order_items']
                        ),
                        details['space_price_service_fee_vat'],
                        details['configuration_price_service_fee_vat'],
                    ]
                ),
                2,
            )

            assert details['vat_9'] == mixin._normal_round(
                sum(
                    [
                        details['space_price_vat'],
                        details['configuration_price_vat'],
                        sum(item['vat'] for item in details['order_items']),
                    ]
                ),
                2,
            )
        elif organisation_vat_rate == 0 and service_vat_rate == 21:
            assert details['vat_21'] == mixin._normal_round(
                sum(
                    [
                        details['space_price_service_fee_vat'],
                        details['configuration_price_service_fee_vat'],
                        sum(
                            sum([item['vat'], item['service_fee_vat']])
                            for item in details['order_items']
                        ),
                    ]
                ),
                2,
            )
            assert details['vat_9'] == 0
        elif organisation_vat_rate == 0 and service_vat_rate == 9:
            assert details['vat_21'] == mixin._normal_round(
                sum(
                    [
                        details['space_price_service_fee_vat'],
                        details['configuration_price_service_fee_vat'],
                        sum(
                            item['service_fee_vat']
                            for item in details['order_items']
                        ),
                    ]
                ),
                2,
            )

            assert details['vat_9'] == mixin._normal_round(
                sum(item['vat'] for item in details['order_items']), 2
            )
        else:
            assert details['vat_21'] == mixin._normal_round(
                sum(
                    [
                        details['space_price_service_fee_vat'],
                        details['configuration_price_service_fee_vat'],
                        sum(
                            item['service_fee_vat']
                            for item in details['order_items']
                        ),
                    ]
                ),
                2,
            )

            assert details['vat_9'] == 0

        assert details['total_vat'] == mixin._normal_round(
            sum([details['vat_21'], details['vat_9']]), 2
        )
        assert details['service_fee_vat'] == mixin._normal_round(
            sum(
                [
                    details['space_price_service_fee_vat'],
                    details['configuration_price_service_fee_vat'],
                    sum(
                        item['service_fee_vat']
                        for item in details['order_items']
                    ),
                ]
            ),
            2,
        )

    async def test_get_subtotal(self):
        mixin = BookingCalculationMixin()

        details = {
            'space_price_with_discount': 100.0,
            'configuration_price_with_discount': 20.0,
            'order_items': [
                {
                    'order_item_price_service_fee_excluded': 10.0,
                },
                {
                    'order_item_price_service_fee_excluded': 20.0,
                },
            ],
        }

        details = mixin.get_subtotal(details)
        assert details['subtotal'] == 150.0

    async def test_get_total_vat_excluded(self):
        mixin = BookingCalculationMixin()

        details = {
            'subtotal': 100.0,
            'service_fee_total': 20.0,
        }

        details = mixin.get_total_vat_excluded(details)
        assert details['total_vat_excl'] == 120.0

    async def test_get_total_vat_included(self):
        mixin = BookingCalculationMixin()

        details = {
            'total_vat_excl': 100.0,
            'total_vat': 20.0,
        }

        details = mixin.get_total_vat_included(details)
        assert details['total_vat_incl'] == 120.0

    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path_without_discount_requested',
            'happy_path_with_discount_requested',
            'happy_path_with_per_hour_services',
            'happy_path_with_no_services',
            'happy_path_with_coupon_applied',
            'happy_path_with_payout_total_calculated',
        ],
    )
    async def test_make_calculations(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        account_protocol,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        query = self._query
        booking_duration = 2.0
        is_discount_requested = test_case in (
            'happy_path_with_discount_requested',
        )

        # get space ID, configuration ID and system service ID
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    space_configuration sc on s.space_id = sc.space_id
            join    venue v on s.venue_id = v.venue_id
            join    venue_service vs on v.venue_id = vs.venue_id
            join    system_service ss on vs.system_service_id = ss.system_service_id
            join    organisation o on v.organisation_id = o.organisation_id
            where   s.discount_percentage > 0
            and     case when $1::bool is true then
                        vs.venue_service_order_type = 'PER_HOUR'
                    else vs.venue_service_order_type = 'PER_ITEM'
                    end
            and     vs.price > 0
            order by random()
            limit   1;
            """,
            test_case == 'happy_path_with_per_hour_services',
        )
        assert space_id
        configuration_id = await conn.fetchval(
            """
            select  sc.configuration_id
            from    space_configuration sc
            where   sc.space_id = $1
            order by random()
            limit   1;
            """,
            space_id,
        )
        assert configuration_id

        service_id = await conn.fetchval(
            """
            select  vs.system_service_id
            from    venue_service vs
            join    system_service ss on vs.system_service_id = ss.system_service_id
            join    venue v on vs.venue_id = v.venue_id
            join    "space" s on v.venue_id = s.venue_id
            where   s.space_id = $1
            and     case when $2::bool is true then
                        vs.venue_service_order_type = 'PER_HOUR'
                    else vs.venue_service_order_type = 'PER_ITEM'
                    end
            and     vs.price > 0
            order by random()
            limit   1;
            """,
            space_id,
            test_case == 'happy_path_with_per_hour_services',
        )
        assert service_id

        service_ids = (
            [service_id] if test_case != 'happy_path_with_no_services' else []
        )
        order_items_input_list = [
            OrderItemInputModel.model_validate(
                {
                    'reference_id': space_id,
                    'order_item_type': OrderItemTypes.SPACE.value,
                    'quantity': 1,
                }
            ),
            OrderItemInputModel.model_validate(
                {
                    'reference_id': configuration_id,
                    'order_item_type': OrderItemTypes.CONFIGURATION.value,
                    'quantity': 1,
                }
            ),
            OrderItemInputModel.model_validate(
                {
                    'reference_id': service_id,
                    'order_item_type': OrderItemTypes.SERVICE.value,
                    'quantity': 1,
                }
            ),
        ]

        coupon_id = None
        if test_case == 'happy_path_with_coupon_applied':
            coupon = await conn.fetchrow(
                """
                insert into coupon(
                    space_id, coupon_code, starts_from, discount_percentage,
                    usage_limit, times_applied, is_active
                )
                select  $1
                ,       'ASQ'
                ,       now() - interval '10 minutes'
                ,       $2
                ,       1
                ,       1
                ,       true
                returning *;
                """,
                space_id,
                COUPON_MOCK['discount_percentage'],
            )
            assert coupon
            coupon_id = coupon['coupon_id']

            await conn.execute(
                """
                insert into rel_account_coupon(account_id, coupon_id, is_used)
                select  $1
                ,       $2
                ,       false;
                """,
                account_protocol.account.account_id,
                coupon_id,
            )

        mixin = BookingCalculationMixin()

        details = await conn.fetchrow_b(
            query,
            space_id=space_id,
            configuration_id=configuration_id,
            service_ids=Values(*service_ids)
            if bool(service_ids)
            else Values(0),
            booking_duration=booking_duration,
            has_services=bool(service_ids),
            account_id=account_protocol.account.account_id,
            coupon_id=coupon_id,
            reservation_limit=settings.RESERVATIONS_LIMIT,
            is_booking_edit_mode=False,
        )
        calculations = mixin.make_calculations(
            calculations=details['calculation_details'],
            input_order_items=order_items_input_list,
            is_discount_requested=is_discount_requested,
            booking_duration=booking_duration,
            is_preliminary=test_case
            != 'happy_path_with_payout_total_calculated',
        )
        assert calculations
        model = BookingCalculationModel.model_validate(calculations)
        assert model.space_price
        assert model.configuration_price is not None
        assert bool(model.order_items) == bool(service_ids)
        assert model.vat_21
        assert model.vat_9 is not None
        assert model.total_vat_incl
        assert model.total_vat_excl
        assert model.total_vat
        assert model.subtotal
        assert (
            bool(model.discount) == is_discount_requested
            or test_case == 'happy_path_with_coupon_applied'
        )
        assert bool(model.payout_total) == (
            test_case == 'happy_path_with_payout_total_calculated'
        )

        if test_case == 'happy_path_with_payout_total_calculated':
            # check payout total is calculated correctly
            assert model.payout_total == mixin._normal_round(
                sum(
                    [
                        model.space_price_with_discount,
                        model.space_price_vat,
                        model.configuration_price_with_discount,
                        model.configuration_price_vat,
                        sum(
                            order_item.order_item_price_service_fee_excluded
                            + order_item.vat
                            for order_item in model.order_items
                        ),
                    ]
                ),
                2,
            )

        for calculated_item in model.order_items:
            # check the service price is correctly multiplied by booking hours
            order_item_price_service_fee_excluded = await conn.fetchval(
                """
                select  vs.price
                from    venue_service vs
                join    venue v on vs.venue_id = v.venue_id
                join    "space" s on v.venue_id = s.venue_id
                where   vs.system_service_id = $1
                and     s.space_id = $2;
                """,
                calculated_item.reference_id,
                space_id,
            )
            if test_case == 'happy_path_with_per_hour_services':
                assert (
                    order_item_price_service_fee_excluded
                    < calculated_item.order_item_price_service_fee_excluded
                )
            else:
                assert (
                    order_item_price_service_fee_excluded
                    == calculated_item.order_item_price_service_fee_excluded
                )
