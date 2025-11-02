"""
backend.tests.space.test_signals
"""

import enum
from datetime import datetime, timedelta

import pytest

from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.calendar.stores.protocols import CalendarEventsProtocol
from backend.apps.space.models import (
    SpaceAvailability,
    SpaceModel,
    SpaceSeoModel,
    SpaceSEOExtraModel,
    SpaceFAQModel,
)
from backend.apps.space.signals.created import Created
from backend.apps.space.signals.deleted import Deleted
from backend.apps.space.signals.listed import (
    Listed,
    CollectionSpacesListed,
    ListedSpaceSeoExtra,
    ListedSpaceFaqs,
)
from backend.apps.space.signals.listed_ import Listed_
from backend.apps.space.signals.listed_spaces_availability import (
    ListedSpacesAvailability,
)
from backend.apps.space.signals.read import Read, ReadSpaceSeo
from backend.apps.space.signals.space_working_time_listed import (
    SpaceWorkingTimeListed,
)
from backend.apps.space.signals.updated import Updated
from backend.apps.space.signals.created_ import Created_
from backend.apps.space.signals.read_ import Read_
from backend.apps.space.signals.favored import Favored
from backend.apps.space.stores.protocols import (
    SpaceWorkingTimeProtocol,
    SpacesAvailabilityProtocol,
    CollectionSpacesProtocol,
    SpaceSeoProtocol,
    SpaceSeoExtraProtocol,
    SpaceFaqsProtocol,
)
from backend.apps.space.stores.protocols import SpaceProtocol, SpacesProtocol
from backend.apps.space.stores.protocols import FavoredSpaceProtocol
from backend.apps.space_category.models import SpaceCategoryModel
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)
from backend.apps.space_service.models import SpaceServiceModel
from backend.apps.space_service.stores.protocols import SpaceServicesProtocol
from backend.apps.venue.models import WorkingTimeModel
from backend.utils.requests_mocks import MOCKED_ZAPIER_RESPONSE

space_data = {
    'venue_id': 60,
    'space_id': 1,
    'space_name': 'Space Name',
    'internal_name': 'Space Name',
    'space_reference': '101',
    'space_description': 'Custom space description',
    'access_instructions': 'On the corner near shopping mall',
    'booking_limit': 100,
    'space_size': 1,
    'has_discount': True,
    'discount_percentage': 10,
    'discount_description': 'description',
    'wifi_name': 'wifi_name',
    'wifi_code': '123',
    'space_booking_type': 'MANUAL',
    'cancellation_th': 10,
    'book_before_min_th': 30,
    'book_before_max_th': 40,
    'host_approval_th': 10,
    'short_day_price': 50,
    'half_day_price': 100,
    'day_price': 100,
    'full_day_price': 200,
    'service_break': 10,
    'label_id': 1,
    'status': 'APPROVED',
    'space_url': '/sdfsdf/sdfgsd/101',
    'is_active': True,
    'space_availability': [],
}
MODEL = SpaceModel(**space_data)


@pytest.mark.asyncio
class TestSignals:
    _space_seo = {
        'space_id': 1,
        'h1': 'Text',
        'language': 'NL',
        'meta_title': 'Text',
        'meta_description': 'Text',
        'h2': 'Text',
        'description': 'Text',
    }

    _space_seo_extras = [
        {
            'space_id': 1,
            'language': 'NL',
            'title': 'Text',
            'description': 'Text',
        }
    ]

    _space_faqs = [
        {
            'space_id': 1,
            'language': 'NL',
            'question': 'Text',
            'answer': 'Text',
        }
    ]

    @staticmethod
    def _get_space_protocol():
        return SpaceProtocol(space=MODEL)

    @staticmethod
    def _get_spaces_protocol():
        return SpacesProtocol(spaces=[MODEL])

    @staticmethod
    def _get_collection_spaces_protocol():
        return CollectionSpacesProtocol(
            result=[MODEL],
            page=1,
            size=12,
            total_pages=1,
        )

    @staticmethod
    def _favored_space_protocol():
        return FavoredSpaceProtocol(account_id=1, space_id=1)

    @staticmethod
    def _get_space_working_time_protocol():
        record = {'week_day': 2, 'open_time': 900, 'close_time': 1300}
        record = WorkingTimeModel(**record)
        return SpaceWorkingTimeProtocol(working_time_records=[record])

    def _get_space_seo_protocol(self):
        return SpaceSeoProtocol(seo=SpaceSeoModel(**self._space_seo))

    def _get_space_seo_extra_protocol(self):
        return SpaceSeoExtraProtocol(
            seo_extra=[
                SpaceSEOExtraModel(**seo_extra)
                for seo_extra in self._space_seo_extras
            ]
        )

    def _get_space_faqs_protocol(self):
        return SpaceFaqsProtocol(
            faqs=[SpaceFAQModel(**faq) for faq in self._space_faqs]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Created_, '_get_space_protocol', OutroProtocol),
            (Created, '_get_space_protocol', GraphOutroProtocol),
            (Read_, '_get_space_protocol', OutroProtocol),
            (Read, '_get_space_protocol', GraphOutroProtocol),
            (Updated, '_get_space_protocol', OutroProtocol),
            (Listed_, '_get_spaces_protocol', OutroProtocol),
            (Listed, '_get_spaces_protocol', GraphOutroProtocol),
            (Favored, '_favored_space_protocol', GraphOutroProtocol),
            (
                SpaceWorkingTimeListed,
                '_get_space_working_time_protocol',
                GraphOutroProtocol,
            ),
            (
                CollectionSpacesListed,
                '_get_collection_spaces_protocol',
                GraphOutroProtocol,
            ),
            (ReadSpaceSeo, '_get_space_seo_protocol', GraphOutroProtocol),
            (
                ListedSpaceSeoExtra,
                '_get_space_seo_extra_protocol',
                GraphOutroProtocol,
            ),
            (ListedSpaceFaqs, '_get_space_faqs_protocol', GraphOutroProtocol),
            (Deleted, '_get_space_protocol', OutroProtocol),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        if signal_class == Created_:
            signal_.input(
                SpaceCategoriesProtocol(
                    space_categories=[
                        SpaceCategoryModel(
                            space_id=1,
                            has_mandatory=True,
                            category_id=1,
                            category_name='We Present',
                        )
                    ]
                )
            )
            assert not signal_.is_active()

            service = {
                'venue_service_id': 1,
                'venue_id': 1,
                'space_id': 1,
                'label_id': 1,
                'is_venue': False,
                'is_space': True,
                'is_present_in_space': True,
                'price': 100.0,
                'vat_rate': 9,
                'max_inventory': 1,
                'system_service_id': 1,
                'system_service_name': 'flatscreen',
                'system_service_type': 'FACILITY',
                'is_vendor_manageable': True,
                'allow_on_demand': True,
                'is_always_on_demand': False,
                'is_inventory_allowed': False,
                'expect_quantity': True,
                'order_type': 'STATIC',
                'venue_service_order_type': 'STATIC',
            }

            signal_.input(
                SpaceServicesProtocol(
                    space_services=[SpaceServiceModel(**service)]
                )
            )

            signal_.input(
                AnalyticsWebhookProtocol(analytics_data=MOCKED_ZAPIER_RESPONSE)
            )
            assert not signal_.is_active()

        if signal_class in (Created, Deleted):
            signal_.input(
                AnalyticsWebhookProtocol(analytics_data=MOCKED_ZAPIER_RESPONSE)
            )
            assert not signal_.is_active()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert result.is_ready


class SpacesAvailabilityListedTestCase(enum.Enum):
    NO_OVERLAP = enum.auto()
    OPENING_OVERLAP = enum.auto()
    CLOSING_OVERLAP = enum.auto()
    OPENING_AND_CLOSING_OVERLAP = enum.auto()
    OPENING_OVERLAP_MULTIPLE_SPACES = enum.auto()
    CLOSING_OVERLAP_MULTIPLE_SLOTS = enum.auto()
    HAS_NO_CALENDAR_EVENTS_INPUT = enum.auto()


@pytest.mark.asyncio
class TestSpacesAvailabilityListedSignal:
    @staticmethod
    def _get_spaces_availability_protocol(test_case):
        records = []

        now = datetime.now()
        start = now.replace(hour=9, minute=0)

        if test_case in (
            SpacesAvailabilityListedTestCase.NO_OVERLAP,
            SpacesAvailabilityListedTestCase.HAS_NO_CALENDAR_EVENTS_INPUT,
        ):
            records = [
                SpaceAvailability(
                    space_availability_id=1,
                    space_id=1,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=True,
                ),
                SpaceAvailability(
                    space_availability_id=2,
                    space_id=1,
                    slot_from=start + timedelta(hours=5),
                    slot_to=start + timedelta(hours=7),
                    is_opened=True,
                ),
            ]
        elif test_case == SpacesAvailabilityListedTestCase.OPENING_OVERLAP:
            records = [
                SpaceAvailability(
                    space_availability_id=1,
                    space_id=1,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=True,
                ),
                SpaceAvailability(
                    space_availability_id=2,
                    space_id=1,
                    slot_from=start + timedelta(hours=3),
                    slot_to=start + timedelta(hours=5),
                    is_opened=True,
                ),
            ]
        elif test_case == SpacesAvailabilityListedTestCase.CLOSING_OVERLAP:
            records = [
                SpaceAvailability(
                    space_availability_id=1,
                    space_id=1,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=False,
                ),
                SpaceAvailability(
                    space_availability_id=2,
                    space_id=1,
                    slot_from=start + timedelta(hours=3),
                    slot_to=start + timedelta(hours=5),
                    is_opened=False,
                ),
            ]
        elif (
            test_case
            == SpacesAvailabilityListedTestCase.OPENING_AND_CLOSING_OVERLAP
        ):
            records = [
                SpaceAvailability(
                    space_availability_id=1,
                    space_id=1,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=True,
                ),
                SpaceAvailability(
                    space_availability_id=2,
                    space_id=1,
                    slot_from=start + timedelta(hours=3),
                    slot_to=start + timedelta(hours=5),
                    is_opened=True,
                ),
                SpaceAvailability(
                    space_availability_id=3,
                    space_id=1,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=False,
                ),
                SpaceAvailability(
                    space_availability_id=4,
                    space_id=1,
                    slot_from=start + timedelta(hours=3),
                    slot_to=start + timedelta(hours=5),
                    is_opened=False,
                ),
            ]
        elif (
            test_case
            == SpacesAvailabilityListedTestCase.OPENING_OVERLAP_MULTIPLE_SPACES
        ):
            records = [
                SpaceAvailability(
                    space_availability_id=1,
                    space_id=1,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=True,
                ),
                SpaceAvailability(
                    space_availability_id=2,
                    space_id=1,
                    slot_from=start + timedelta(hours=3),
                    slot_to=start + timedelta(hours=5),
                    is_opened=True,
                ),
                SpaceAvailability(
                    space_availability_id=3,
                    space_id=2,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=True,
                ),
                SpaceAvailability(
                    space_availability_id=4,
                    space_id=2,
                    slot_from=start + timedelta(hours=3),
                    slot_to=start + timedelta(hours=5),
                    is_opened=True,
                ),
            ]
        elif (
            test_case
            == SpacesAvailabilityListedTestCase.CLOSING_OVERLAP_MULTIPLE_SLOTS
        ):
            records = [
                SpaceAvailability(
                    space_availability_id=1,
                    space_id=1,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=2),
                    is_opened=False,
                ),
                SpaceAvailability(
                    space_availability_id=2,
                    space_id=1,
                    slot_from=start + timedelta(hours=2),
                    slot_to=start + timedelta(hours=3),
                    is_opened=False,
                ),
                SpaceAvailability(
                    space_availability_id=3,
                    space_id=2,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=False,
                ),
                SpaceAvailability(
                    space_availability_id=4,
                    space_id=2,
                    slot_from=start + timedelta(hours=3),
                    slot_to=start + timedelta(hours=5),
                    is_opened=False,
                ),
                SpaceAvailability(
                    space_availability_id=5,
                    space_id=3,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=False,
                ),
                SpaceAvailability(
                    space_availability_id=6,
                    space_id=3,
                    slot_from=start + timedelta(hours=3),
                    slot_to=start + timedelta(hours=5),
                    is_opened=False,
                ),
                SpaceAvailability(
                    space_availability_id=7,
                    space_id=4,
                    slot_from=start + timedelta(hours=1),
                    slot_to=start + timedelta(hours=3),
                    is_opened=False,
                ),
                SpaceAvailability(
                    space_availability_id=8,
                    space_id=4,
                    slot_from=start + timedelta(hours=4),
                    slot_to=start + timedelta(hours=5),
                    is_opened=False,
                ),
            ]
        return SpacesAvailabilityProtocol(spaces_availability=records)

    @pytest.mark.parametrize(
        'test_case,expected_slots',
        [
            (SpacesAvailabilityListedTestCase.NO_OVERLAP, 2),
            (SpacesAvailabilityListedTestCase.HAS_NO_CALENDAR_EVENTS_INPUT, 2),
            (SpacesAvailabilityListedTestCase.OPENING_OVERLAP, 1),
            (SpacesAvailabilityListedTestCase.CLOSING_OVERLAP, 1),
            (SpacesAvailabilityListedTestCase.OPENING_AND_CLOSING_OVERLAP, 2),
            (
                SpacesAvailabilityListedTestCase.OPENING_OVERLAP_MULTIPLE_SPACES,
                2,
            ),
            (
                SpacesAvailabilityListedTestCase.CLOSING_OVERLAP_MULTIPLE_SLOTS,
                5,
            ),
        ],
    )
    async def test_spaces_availability_listed(self, test_case, expected_slots):
        signal_ = ListedSpacesAvailability()

        spaces_availability_protocol = self._get_spaces_availability_protocol(
            test_case
        )
        signal_.input(spaces_availability_protocol)
        assert signal_.is_active()

        if (
            test_case
            != SpacesAvailabilityListedTestCase.HAS_NO_CALENDAR_EVENTS_INPUT
        ):
            calendar_events_protocol = CalendarEventsProtocol(
                calendar_events=[]
            )
            signal_.input(calendar_events_protocol)
            assert signal_.is_active()

        result = await signal_.output()
        assert isinstance(result, GraphOutroProtocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')

        assert len(result.response) == expected_slots
