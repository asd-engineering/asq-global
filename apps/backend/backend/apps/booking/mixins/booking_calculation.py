"""
backend.apps.booking.mixins.booking_calculation
"""

import math

from collections import namedtuple
from datetime import datetime
from typing import Any, Dict, List, Union, Optional

from backend.apps.order_item.validators.models import (
    OrderItemInputModel,
    OrderItemPreliminaryCalculationInputModel,
)
from backend.main import settings

Price = namedtuple('Price', ['minimal', 'half', 'day', 'full'])


class BookingCalculationMixin:
    """
    Mixin with the helper methods to calculate the space price depending on the selected time slots.
    """

    @staticmethod
    def _normal_round(number: float, decimals: int) -> float:
        """
        Round a number according to the mathematical rules.
        """

        multiplier = 10**decimals
        return math.floor(number * multiplier + 0.5) / multiplier

    def make_calculations(
        self,
        calculations: Dict[str, Any],
        input_order_items: List[
            Union[
                OrderItemPreliminaryCalculationInputModel, OrderItemInputModel
            ]
        ],
        is_discount_requested: bool,
        booking_duration: float,
        is_preliminary: bool = True,
    ) -> Dict[str, Any]:
        """
        Execute all booking calculations
        """

        calculations['discount'] = 0.0
        coupon = calculations.get('coupon') or {}

        # add quantity from input to the calculation details
        for item in calculations['order_items']:
            for input_item in input_order_items:
                if item['reference_id'] == input_item.reference_id:
                    item['quantity'] = input_item.quantity

        # override space discount by the coupon discount if applied
        discount_rate = coupon.get(
            'discount_percentage', 0
        ) or calculations.get('discount_rate', 0)
        calculations['discount_rate'] = discount_rate

        # override discount requested boolean if the coupon is applied
        is_discount_requested = bool(coupon) or is_discount_requested
        discount_factor = self.get_discount_factor(
            is_discount_requested, discount_rate
        )

        # calculate space price depending on the booking duration
        space_prices_namedtuple = self.get_prices_namedtuple(
            calculations['short_day_price'],
            calculations['half_day_price'],
            calculations['day_price'],
            calculations['full_day_price'],
        )
        space_price = self.calculate_space_price(
            booking_duration, space_prices_namedtuple
        )
        calculations['space_price_service_fee_excluded'] = space_price

        # apply discounts
        calculations = self.apply_discounts(
            calculations, discount_factor, coupon
        )

        # apply quantity multipliers to the facility prices
        calculations = self.apply_quantity_multipliers(calculations)

        # add service fee
        calculations = self.add_service_fees(calculations, coupon)

        # add VAT
        calculations = self.add_vats(calculations)

        calculations[
            'space_price_with_service_fee_vat_excl'
        ] = self._normal_round(
            sum(
                [
                    calculations['space_price_with_discount'],
                    calculations['space_price_with_discount_service_fee'],
                ]
            ),
            2,
        )

        calculations['space_price'] = self._normal_round(
            sum(
                [
                    calculations['space_price_with_discount'],
                    calculations['space_price_with_discount_service_fee'],
                    calculations['space_vat_total'],
                ]
            ),
            2,
        )

        calculations[
            'configuration_price_with_service_fee_vat_excl'
        ] = self._normal_round(
            sum(
                [
                    calculations['configuration_price_with_discount'],
                    calculations[
                        'configuration_price_with_discount_service_fee'
                    ],
                ]
            ),
            2,
        )

        calculations['configuration_price'] = self._normal_round(
            sum(
                [
                    calculations['configuration_price_with_discount'],
                    calculations[
                        'configuration_price_with_discount_service_fee'
                    ],
                    calculations['configuration_vat_total'],
                ]
            ),
            2,
        )

        # summarize
        calculations = self.get_service_fee_total(calculations)
        calculations = self.get_subtotal(calculations)
        calculations = self.get_total_vat_excluded(calculations)
        calculations = self.get_total_vat_included(calculations)

        if not is_preliminary:
            calculations = self.get_payout_details(calculations)

        for item in calculations['order_items']:
            item[
                'order_item_price_with_service_fee_vat_excl'
            ] = self._normal_round(
                sum(
                    [
                        item['order_item_price_service_fee_excluded'],
                        item['service_fee'],
                    ]
                ),
                2,
            )

            item['order_item_total'] = self._normal_round(
                sum(
                    [
                        item['order_item_price_service_fee_excluded'],
                        item['service_fee'],
                        item['vat_total'],
                    ]
                ),
                2,
            )
        calculations['service_fee_total_vat_incl'] = self._normal_round(
            calculations['service_fee_total']
            + calculations['service_fee_vat'],
            2,
        )
        return calculations

    @staticmethod
    def get_booking_duration_in_hours(
        booking_start: datetime, booking_end: datetime
    ) -> float:
        """
        Calculate the booking duration in hours given the start and end datetime objects.
        """

        booking_duration = booking_end - booking_start
        booking_duration_in_seconds = booking_duration.total_seconds()
        return booking_duration_in_seconds / 3600

    def get_discount_factor(
        self, is_discount_requested: bool, discount_rate: int
    ) -> float:
        """
        Get discount factor.
        I.e., if the discount is requested by the guest and the discount rate is 10% then the discount factor
        is 0.9. Given the space price EUR 100, the price with the discount is calculated as below:
        Example: EUR 100 * 0.9 = EUR 90.

        When the discount has not been requested or the discount rate is not defined, the factor is 1.
        Multiplying the price by 1 will not affect the price (always return the same).
        """

        return (
            self._normal_round((100 - discount_rate) / 100, 2)
            if is_discount_requested
            else 1
        )

    @staticmethod
    def get_prices_namedtuple(
        short_day_price: float,
        half_day_price: float,
        day_price: float,
        full_day_price: float,
    ) -> Price:
        """
        Build the namedtuple object with the space basic prices.
        """

        return Price(
            short_day_price, half_day_price, day_price, full_day_price
        )

    def calculate_space_price(
        self, duration_in_hours: float, prices: Price
    ) -> float:
        """
        Map booking hours range to the specific space price.

        Definitions:
        SDP - short day price (min allowed price) - value for example 500
        HDP - half day price for 4 hours - value for example 1100
        DP - day price for 8 hours - value for example 1450
        FDP - full day price (day + evening) for 12 hours - value for example 1800

        Calculation examples:
        1.  Booking is < 4 hrs - calculate the price by formula:
            price = HDP / 4 * number of hours

            a. if calculated price is below SDP - minimal price is applied
            I.e.,
            1 hour booking = 1100 / 4 * 1 = 275. Below SPD (275 < 500), return 500
            1.5 hours booking = 1100 / 4 * 1.5 = 412.5. Below SPD (412.5 < 500), return 500

            b. if calculated price is above or equals SPD - calculated price is applied
            I.e.,
            2 hours booking = 1100 / 4 * 2 = 550. Above SPD (550 > 500), return 550
            3 hours booking = 1100 / 4 * 3 = 825. Above SPD (825 > 500), return 825

        2.  Booking == 4 hrs. Return HDP

        3.  Booking is < 8 hrs but > 4 hrs - calculate the price by formula:
            price = HDP + (DP - HDP) / 4 * number of hours difference from 4
            I.e.,
            5 hours booking = 1100 + (1450 - 1100) / 4 * 1, return 1187.5
            6 hours booking = 1100 + (1450 - 1100) / 4 * 2, return 1275
            6.5 hours booking = 1100 + (1450 - 1100) / 4 * 2.5, return 1318.75
            ...

        4.  Booking == 8 hrs. Return DP

        5.  Booking is < 12 hrs but > 8 hrs - calculate the price by formula:
            price = DP + (FDP - DP) / 4 * number of hours difference from 8
            I.e.,
            9 hours booking = 1450 + (1800 - 1450) / 4 * 1, return 1537.5
            11 hours booking = 1450 + (1800 - 1450) / 4 * 3, return 1712.5
            ...

        6.  Booking >= 12 hrs. Return FDP
        """

        price_mapping = {4.0: prices.half, 8.0: prices.day, 12.0: prices.full}

        try:
            price = price_mapping[duration_in_hours]
        except KeyError:
            if duration_in_hours < 4.0:
                price = self._calculate_custom_price(
                    base_price=prices.half,
                    next_price=prices.minimal,
                    base_hours=4.0,
                    booking_hours=duration_in_hours,
                    less_than_four=True,
                )
            elif 4.0 < duration_in_hours < 8.0:
                price = self._calculate_custom_price(
                    prices.half, prices.day, 4.0, duration_in_hours
                )
            elif 8.0 < duration_in_hours < 12.0:
                price = self._calculate_custom_price(
                    prices.day, prices.full, 8.0, duration_in_hours
                )
            else:
                price = prices.full

        return price

    def _calculate_custom_price(
        self,
        base_price: float,
        next_price: float,
        base_hours: float,
        booking_hours: float,
        less_than_four: bool = False,
    ) -> float:
        """
        Custom booking hours range price calculation.
        """

        if less_than_four:
            price = base_price / 4 * booking_hours
            price = max(price, next_price)
        else:
            price = base_price + (next_price - base_price) / 4 * (
                booking_hours - base_hours
            )
        return self._normal_round(price, 2)

    def apply_quantity_multipliers(
        self, calculations: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Multiply the service price by the quantity.
        Example: service price is EUR 10, quantity is 3. Returning service price is EUR 30.
        """

        for item in calculations['order_items']:
            if item.get('quantity', 1) > 1:
                item[
                    'order_item_price_service_fee_excluded'
                ] = self._normal_round(
                    item['order_item_price_service_fee_excluded']
                    * item.get('quantity', 1),
                    2,
                )
        return calculations

    def apply_discounts(
        self,
        calculations: Dict[str, Any],
        discount_factor: float,
        coupon: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Apply discount factor to the space and configuration prices if requested.
        Skip the discount application if the coupon is general.

        Example: configuration price is EUR 10, discount factor is 0.9 (10% discount), returning price is EUR 9.
        """

        if (
            coupon
            and not coupon.get('space_id')
            and not coupon.get('venue_id')
        ):
            discount_factor = 1  # skip discount application

        # space price
        calculations['space_price_with_discount'] = self._apply_discount(
            calculations['space_price_service_fee_excluded'],
            discount_factor,
        )
        calculations['space_price_discount'] = (
            calculations['space_price_service_fee_excluded']
            - calculations['space_price_with_discount']
        )
        calculations['discount'] += calculations['space_price_discount']

        # configuration price
        calculations[
            'configuration_price_with_discount'
        ] = self._apply_discount(
            calculations['configuration_price_service_fee_excluded'],
            discount_factor,
        )
        calculations['configuration_price_discount'] = (
            calculations['configuration_price_service_fee_excluded']
            - calculations['configuration_price_with_discount']
        )
        calculations['discount'] += calculations[
            'configuration_price_discount'
        ]
        calculations['discount'] = self._normal_round(
            calculations['discount'], 2
        )

        return calculations

    def _apply_discount(self, price: float, discount_factor: float) -> float:
        """
        Get a price with discount applied.
        """

        return self._normal_round(price * discount_factor, 2)

    def _get_service_fee(self, price: float, rate: int) -> float:
        """
        Get service fee amount of the provided price.
        """

        return self._normal_round(price * rate / 100, 2)

    def add_service_fees(
        self, calculations: Dict[str, Any], coupon: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Add service fee amounts.
        If the coupon is general, apply the coupon discount to the service fee.

        Example:
        Space price is EUR 100, service fee rate is 10%. The service fee is EUR 10.
        If the general coupon is applied with a 10% discount, the service fee is EUR 0.
        If the general coupon is applied with a 5% discount, the service fee is EUR 5.
        """

        normal_service_fee_rate = calculations.get(
            'service_fee_rate', settings.DEFAULT_SERVICE_FEE_RATE
        )
        service_fee_rate_with_coupon = normal_service_fee_rate
        is_coupon_general = (
            coupon
            and not coupon.get('space_id')
            and not coupon.get('venue_id')
        )

        if is_coupon_general:
            general_coupon_discount = coupon.get('discount_percentage', 0)
            service_fee_rate_with_coupon -= general_coupon_discount
            if general_coupon_discount > normal_service_fee_rate:
                # workaround for the case when the coupon discount is higher than the service fee rate:
                # the service fee discount must not be higher than the default service fee rate
                service_fee_rate_with_coupon = 0

        # space service fee
        calculations['space_price_service_fee'] = self._get_service_fee(
            calculations['space_price_service_fee_excluded'],
            service_fee_rate_with_coupon,
        )
        calculations[
            'space_price_with_discount_service_fee'
        ] = self._get_service_fee(
            calculations['space_price_with_discount'],
            service_fee_rate_with_coupon,
        )
        if is_coupon_general:
            calculations['discount'] += (
                self._get_service_fee(
                    calculations['space_price_with_discount'],
                    normal_service_fee_rate,
                )
                - calculations['space_price_with_discount_service_fee']
            )

        # configuration service fee
        calculations[
            'configuration_price_service_fee'
        ] = self._get_service_fee(
            calculations['configuration_price_service_fee_excluded'],
            service_fee_rate_with_coupon,
        )
        calculations[
            'configuration_price_with_discount_service_fee'
        ] = self._get_service_fee(
            calculations['configuration_price_with_discount'],
            service_fee_rate_with_coupon,
        )
        if is_coupon_general:
            calculations['discount'] += (
                self._get_service_fee(
                    calculations['configuration_price_with_discount'],
                    normal_service_fee_rate,
                )
                - calculations['configuration_price_with_discount_service_fee']
            )

        # apply service fee on discount amount
        discount_service_fee = self._get_service_fee(
            calculations['discount'], service_fee_rate_with_coupon
        )
        calculations['discount'] += discount_service_fee
        calculations['discount'] = self._normal_round(
            calculations['discount'], 2
        )

        # service fee for additional order items
        for item in calculations['order_items']:
            item['service_fee'] = self._get_service_fee(
                item['order_item_price_service_fee_excluded'],
                service_fee_rate_with_coupon,
            )
            if is_coupon_general:
                calculations['discount'] += (
                    self._get_service_fee(
                        item['order_item_price_service_fee_excluded'],
                        normal_service_fee_rate,
                    )
                    - item['service_fee']
                )
        return calculations

    @staticmethod
    def get_service_fee_total(calculations: Dict[str, Any]) -> Dict[str, Any]:
        """
        Summarize the service fee values.
        """

        calculations['service_fee_total'] = calculations[
            'space_price_with_discount_service_fee'
        ]
        calculations['service_fee_total'] += calculations[
            'configuration_price_with_discount_service_fee'
        ]
        for item in calculations['order_items']:
            calculations['service_fee_total'] += item['service_fee']

        return calculations

    def _add_vat(self, price: float, rate: int) -> float:
        """
        Calculate the VAT of the provided price.
        """

        return self._normal_round(price * rate / 100, 2)

    def add_vats(self, calculations: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add VAT amount.
        """

        # Organisation VAT rate from the database
        vat_rate = calculations.get('vat_rate', 21)
        vat_rate_map = {
            21: 'vat_21',
            9: 'vat_9',
        }
        calculations['vat_21'] = 0
        calculations['vat_9'] = 0
        calculations['service_fee_vat'] = 0

        # get VAT of the space price
        calculations['space_price_vat'] = self._add_vat(
            calculations['space_price_with_discount'], vat_rate
        )
        # get VAT of the space price service fee
        calculations['space_price_service_fee_vat'] = self._add_vat(
            calculations['space_price_with_discount_service_fee'],
            settings.DEFAULT_SERVICE_FEE_VAT_RATE,
        )
        calculations['service_fee_vat'] += calculations[
            'space_price_service_fee_vat'
        ]
        # get space VAT total
        calculations['space_vat_total'] = self._normal_round(
            sum(
                [
                    calculations['space_price_vat'],
                    calculations['space_price_service_fee_vat'],
                ]
            ),
            2,
        )
        # add space VATs to the total
        calculations['vat_21'] += calculations['space_price_service_fee_vat']
        if vat_rate > 0:
            calculations[vat_rate_map[vat_rate]] += calculations[
                'space_price_vat'
            ]

        # get VAT of the configuration price
        calculations['configuration_price_vat'] = self._add_vat(
            calculations['configuration_price_with_discount'], vat_rate
        )
        # get VAT of the configuration price service fee
        calculations['configuration_price_service_fee_vat'] = self._add_vat(
            calculations['configuration_price_with_discount_service_fee'],
            settings.DEFAULT_SERVICE_FEE_VAT_RATE,
        )
        calculations['service_fee_vat'] += calculations[
            'configuration_price_service_fee_vat'
        ]
        # get configuration VAT total
        calculations['configuration_vat_total'] = self._normal_round(
            sum(
                [
                    calculations['configuration_price_vat'],
                    calculations['configuration_price_service_fee_vat'],
                ]
            ),
            2,
        )
        # add configuration VATs to the total
        calculations['vat_21'] += calculations[
            'configuration_price_service_fee_vat'
        ]
        if vat_rate > 0:
            calculations[vat_rate_map[vat_rate]] += calculations[
                'configuration_price_vat'
            ]

        for item in calculations['order_items']:
            # get VAT of the facility
            item['vat'] = self._add_vat(
                item['order_item_price_service_fee_excluded'], item['vat_rate']
            )
            # get VAT of the facility service fee
            item['service_fee_vat'] = self._add_vat(
                item['service_fee'], 21
            )  # TODO: Move to settings
            calculations['service_fee_vat'] += item['service_fee_vat']
            # get service VAT total
            item['vat_total'] = self._normal_round(
                sum(
                    [
                        item['vat'],
                        item['service_fee_vat'],
                    ]
                ),
                2,
            )

            # add service VATs to the total
            calculations['vat_21'] += item['service_fee_vat']
            if item['vat_rate'] > 0:
                calculations[vat_rate_map[item['vat_rate']]] += item['vat']

        calculations['total_vat'] = self._normal_round(
            calculations['vat_21'] + calculations['vat_9'], 2
        )

        calculations['vat_21'] = self._normal_round(calculations['vat_21'], 2)
        calculations['vat_9'] = self._normal_round(calculations['vat_9'], 2)
        calculations['service_fee_vat'] = self._normal_round(
            calculations['service_fee_vat'], 2
        )

        return calculations

    def get_subtotal(self, calculations: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate the order subtotal (sum of all order item net prices).
        """

        calculations['subtotal'] = self._normal_round(
            sum(
                [
                    calculations['space_price_with_discount'],
                    calculations['configuration_price_with_discount'],
                    sum(
                        item['order_item_price_service_fee_excluded']
                        for item in calculations['order_items']
                    ),
                ]
            ),
            2,
        )

        return calculations

    def get_total_vat_excluded(
        self, calculations: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate the order total (VAT excluded).

        The total is a sum of order subtotal and service fee total.
        """

        calculations['total_vat_excl'] = self._normal_round(
            sum(
                [
                    calculations['subtotal'],
                    calculations['service_fee_total'],
                ]
            ),
            2,
        )
        return calculations

    def get_total_vat_included(
        self, calculations: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate the order total (VAT included).

        The total is a sum of total VAT excluded and VAT.
        """

        calculations['total_vat_incl'] = self._normal_round(
            sum(
                [
                    calculations['total_vat_excl'],
                    calculations['total_vat'],
                ]
            ),
            2,
        )
        return calculations

    def get_payout_details(
        self, calculations: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate the payout amount.

        The total is a sum of order item net prices + VAT.
        """

        payout_total = 0.0
        payout_total += calculations['space_price_with_discount']
        payout_total += calculations['space_price_vat']
        payout_total += calculations['configuration_price_with_discount']
        payout_total += calculations['configuration_price_vat']

        for order_item in calculations.get('order_items', []):
            payout_total += order_item['order_item_price_service_fee_excluded']
            payout_total += order_item['vat']

        calculations['payout_total'] = self._normal_round(payout_total, 2)
        return calculations
