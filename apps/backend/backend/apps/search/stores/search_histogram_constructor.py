"""
backend.apps.search.stores.search_histogram_constructor
"""

from typing import Any, Dict, List, Tuple

from backend.apps.search.stores.protocols import (
    FoundLocationsProtocol,
    SearchHistogramProtocol,
)
from backend.apps.space.types import SpaceBookingTypes
from backend.apps.venue.types import VenueType
from backend.main import settings
from backend.reflow import Flowable


class SearchHistogramConstructor(Flowable):
    """
    FoundLocationsProtocol
        -> ( SearchHistogramConstructor ) -> SearchHistogramProtocol
    """

    # Inputs
    _found_locations: FoundLocationsProtocol

    async def output(self) -> SearchHistogramProtocol:
        """
        Producing strongly typed output for other step-components
        """

        available_filters = {}
        hits = self._found_locations.hits
        found_spaces = []

        for hit in hits:
            if spaces := hit.get('spaces', []):
                found_spaces.extend(spaces)

        (
            available_filters['attendees_from'],
            available_filters['attendees_to'],
        ) = self._calculate_attendees_range(found_spaces)

        available_filters['configurations'] = self._get_available_filters(
            found_spaces, 'configurations'
        )

        available_filters['facilities'] = self._get_available_filters(
            found_spaces, 'facilities'
        )

        available_filters['features'] = self._get_available_filters(
            found_spaces, 'features'
        )

        available_filters[
            'is_direct_booking'
        ] = self._define_direct_booking_type(found_spaces)

        available_filters['is_favorite'] = self._define_is_favorite(
            found_spaces
        )

        available_filters['is_social'] = self._define_social_venue_type(hits)

        available_filters[
            'is_post_payment'
        ] = self._define_post_payment_locations(found_spaces)

        (
            available_filters['price_from'],
            available_filters['price_to'],
        ) = self._calculate_price_range(found_spaces)

        price_histogram = {
            'min_price': available_filters['price_from'],
            'max_price': available_filters['price_to'],
            'bins': self._sort_space_prices_into_bins(found_spaces),
        }

        return SearchHistogramProtocol(
            available_filters=available_filters,
            price_histogram=price_histogram,
        )

    @staticmethod
    def _calculate_attendees_range(
        found_spaces: List[Dict[str, Any]]
    ) -> Tuple[Any, Any]:
        """
        Calculate the allowed attendees range across all the found spaces.
        """

        guest_numbers = set()
        for space in found_spaces:
            if space.get('attendees'):
                guest_numbers.add(space['attendees']['min_guests'])
                guest_numbers.add(space['attendees']['max_guests'])

        return min(guest_numbers, default=None), max(
            guest_numbers, default=None
        )

    @staticmethod
    def _calculate_price_range(
        found_spaces: List[Dict[str, Any]]
    ) -> Tuple[Any, Any]:
        """
        Calculate the allowed price range across all the found spaces.
        """

        prices = {space['half_day_price'] for space in found_spaces}
        min_price = min(prices, default=None)
        max_price = max(prices, default=None)
        return min_price, max_price

    @staticmethod
    def _define_is_favorite(found_spaces: List[Dict[str, Any]]) -> bool:
        """
        Define if there is at least one favorite space.
        """

        return any(
            space['is_favorite']
            for space in found_spaces
            if space.get('is_favorite')
        )

    @staticmethod
    def _define_direct_booking_type(
        found_spaces: List[Dict[str, Any]]
    ) -> bool:
        """
        Define if there is at least one space with direct booking type.
        """

        return any(
            space['booking_type'] == SpaceBookingTypes.DIRECT.value
            for space in found_spaces
            if space.get('booking_type')
        )

    @staticmethod
    def _define_social_venue_type(locations: List[Dict[str, Any]]) -> bool:
        """
        Define if there is at least one venue with social type.
        """

        return any(
            location['venue_type'] == VenueType.SOCIAL.value
            for location in locations
            if location.get('venue_type')
        )

    @staticmethod
    def _define_post_payment_locations(
        found_spaces: List[Dict[str, Any]]
    ) -> bool:
        """
        Define if there is at least one space with the post payment option.
        """

        return any(
            space['is_afterpay_allowed']
            for space in found_spaces
            if space.get('is_afterpay_allowed')
        )

    @staticmethod
    def _get_available_filters(
        found_spaces: List[Dict[str, Any]], filter_name: str
    ) -> List[int]:
        """
        Get available filters for the found spaces.

        Filter name can be one of:
        - `activities'
        - `configurations'
        - `facilities`
        - `features`

        For each space found the selected filter is fetched by the key name.
        The value then is added to the initial set of values.
        The final set of values is sorted and returned as a list of unique entity IDs which are
        available for filtering.
        """

        availability_list = set()

        for space in found_spaces:
            available_space_attribute_ids = space.get(filter_name) or []
            availability_list.update(available_space_attribute_ids)
        return sorted(availability_list)

    @staticmethod
    def histogram(prices_array: List[float], num_bins: int):
        """
        Create histogram from the given array of prices.
        """

        # Calculate the minimum and maximum values in the array
        min_value = min(prices_array)
        max_value = max(prices_array)

        # Calculate the width of each bin
        bin_width = (max_value - min_value) / num_bins

        # Initialize an array to store the histogram counts
        histogram_counts = [0] * num_bins

        # Iterate through each element in the array and increment the corresponding bin count
        for price in prices_array:
            try:
                bin_index = int((price - min_value) / bin_width)
            except ZeroDivisionError:
                bin_index = 0

            if bin_index == num_bins:
                bin_index -= 1
            histogram_counts[bin_index] += 1

        histogram_counts = [x for x in histogram_counts if x != 0]

        # Calculate the bin edges
        bin_edges = [min_value + i * bin_width for i in range(num_bins + 1)]

        return histogram_counts, bin_edges

    def _sort_space_prices_into_bins(
        self, found_spaces: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        The price histogram. It contains the space prices divided into bins.
        The number of the bins is declared in the project settings.

        Example:
        space_prices = [10, 20, 30, 40, 50]
        bins_number = 2
        result = [
            {
                'from': 10,
                'to': 30,
                'count': 2
            },
            {
                'from': 30,
                'to': 50,
                'count': 3
        ]

        Space prices were distributed to 2 buckets (bins).
        First bin contains space prices starting from 10 (included) and up to 30 (excluded). In the example list
        there are only 2 prices that match the bin - 10 and 20. So the bin count is 2.
        Second bin contains space prices starting from 30 (included) and up to the 50 (also included). In the last bin
        the right border is always included to the bin.
        In the example list there are 3 prices that match the condition. The bin count is 3.
        """

        # sort the space prices
        space_prices = list(
            {space['half_day_price'] for space in found_spaces}
        )
        space_prices.sort()

        if space_prices:
            # create a histogram out of the sorted prices list
            histogram, bin_edges = self.histogram(
                space_prices, num_bins=settings.PRICE_HISTOGRAM_NUM_BINS
            )

            # zip two result arrays into one list of tuples
            zipped_array = list(zip(histogram, bin_edges))
            zipped_array_length = len(zipped_array)

            # create a list of dictionaries (bins) for a search result
            bins = [
                {
                    'from': round(float(zipped_array[i][1]), 2),
                    'to': round(float(zipped_array[i + 1][1]), 2)
                    if i != zipped_array_length - 1
                    else max(space_prices),
                    'count': int(zipped_array[i][0]),
                }
                for i in range(zipped_array_length)
            ]
        else:
            bins = []

        return bins
