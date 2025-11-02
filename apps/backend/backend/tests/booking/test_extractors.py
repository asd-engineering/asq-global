"""
backend.tests.booking.test_extractors
"""

from datetime import datetime, timedelta

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from pydantic import ValidationError
from backend.apps.base.protocols import (
    IntroProtocol,
    GraphIntroProtocol,
)
from backend.apps.booking.extractors.extracted_booking_cancellation_fields import (
    ExtractedBookingCancellationFields,
)
from backend.apps.booking.extractors.extracted_booking_edit_mode import (
    ExtractedBookingEditMode,
    ExtractedBookingEditMode_,
)
from backend.apps.booking.extractors.extracted_booking_hash import (
    ExtractedBookingHash,
)
from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.extractors.extracted_booking_id_ import (
    ExtractedBookingId_,
)
from backend.apps.booking.extractors.extracted_booking_overview_filter import (
    ExtractedBookingOverviewFilter,
)
from backend.apps.booking.extractors.extracted_booking_timeslots import (
    ExtractedBookingTimeslots,
)
from backend.apps.booking.extractors.extracted_booking_update_fields import (
    ExtractedBookingUpdateFields,
)
from backend.apps.booking.extractors.extracted_booking_fields import (
    ExtractedBookingFields_,
)
from backend.apps.booking.extractors.extracted_booking_meeting_fields import (
    ExtractedBookingMeetingFields,
)
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
    ExtractedBookingFieldsProtocol,
    ExtractedBookingUpdateFieldsProtocol,
    ExtractedBookingMeetingFieldsProtocol,
    ExtractedBookingTimeslotsProtocol,
    ExtractedBookingHashProtocol,
    ExtractedBookingCancellationFieldsProtocol,
    ExtractedBookingEditModeProtocol,
    ExtractedBookingOverviewFilterProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest, RequestDataError
from backend.utils.graphql_request_context import GraphQLRequestContext


BOOKING_ID = 1
BOOKING_START = datetime.now() + timedelta(days=5)
BOOKING_END = BOOKING_START + timedelta(hours=4)
VALID_SPACE_BOOKING_FIELDS = {
    'space_id': 1,
    'space_configuration_id': 1,
    'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
    'booking_end': f'{BOOKING_END:%Y-%m-%d %H:%M}',
    'attendees': 2,
    'offer_validity_time': 30,
}
INVALID_SPACE_BOOKING_FIELDS = {
    'space_id': 1,
    'space_configuration_id': 1,
    'booking_start': f'{BOOKING_START:%Y-%m-%d %H:%M}',
    'attendees': 2,
    'offer_validity_time': 30,
}


@pytest.mark.asyncio
class TestExtractedBookingMeetingFields:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['input'] = {
            'meeting_name': 'Blah-blah',
            'is_afterpay_requested': True,
        }

        if test_case == 'mandatory_field_missing':
            req['input'] = {'meeting_description': 'Blah-blah'}
        elif test_case == 'code_injection':
            req['input'] = {
                'meeting_name': '<div>test</div>',
                'meeting_description': '<div>test</div>',
            }

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_fields', not_raises(Exception)),
            ('mandatory_field_missing', pytest.raises(ValidationError)),
            ('code_injection', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_booking_meeting_fields(
        self,
        expected_error,
        test_case,
    ):
        extractor = ExtractedBookingMeetingFields()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()

            assert isinstance(result, ExtractedBookingMeetingFieldsProtocol)
            assert result.booking_meeting_fields
            assert result.booking_meeting_fields.is_afterpay_requested


@pytest.mark.asyncio
class TestExtractedBookingUpdateFields:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['input'] = {'is_visible': False}

        if test_case == 'invalid_booking_update_fields':
            req['input'] = {'meeting_description': 'Blah-blah'}
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_update_fields', not_raises(Exception)),
            ('invalid_booking_update_fields', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_booking_update_fields(
        self,
        test_case,
        expected_error,
    ):
        extractor = ExtractedBookingUpdateFields()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()

            assert isinstance(result, ExtractedBookingUpdateFieldsProtocol)
            assert result.booking_fields


@pytest.mark.asyncio
class TestExtractedBookingFields_:
    @staticmethod
    def _get_intro_protocol(test_case):
        request_body = VALID_SPACE_BOOKING_FIELDS.copy()
        method = 'POST' if test_case != 'invalid_request_method' else 'GET'

        if test_case == 'invalid_booking_fields':
            request_body = INVALID_SPACE_BOOKING_FIELDS.copy()

        def json_():
            return request_body

        req = make_mocked_request(method, '/')

        if test_case != 'invalid_request_method':
            req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_fields', not_raises(Exception)),
            ('invalid_request_method', pytest.raises(JsonBadRequest)),
            ('invalid_booking_fields', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_booking_fields_(
        self,
        test_case,
        expected_error,
    ):
        extractor = ExtractedBookingFields_()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()

            assert isinstance(result, ExtractedBookingFieldsProtocol)
            assert result.booking_fields


@pytest.mark.asyncio
class TestExtractedBookingHash:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context = {}

        if test_case == 'hash_in_request':
            req['booking_hash'] = 'aaaaaaaa'
        elif test_case == 'hash_in_context':
            context['booking_hash'] = 'aaaaaaaa'
        elif test_case == 'hash_in_request_input':
            req['input'] = {'booking_hash': 'aaaaaaaa'}

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'hash_in_request',
            'hash_in_context',
            'hash_in_request_input',
            'no_hash',
        ],
    )
    async def test_extracted_booking_hash(
        self,
        test_case,
    ):
        extractor = ExtractedBookingHash()
        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()

        assert isinstance(result, ExtractedBookingHashProtocol)
        assert bool(result.booking_hash) == (test_case != 'no_hash')


@pytest.mark.asyncio
class TestExtractedBookingId:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context = {}

        if test_case == 'booking_id_in_request':
            req['booking_id'] = 1
        elif test_case == 'booking_id_in_context':
            context['booking_id'] = 1
        elif test_case == 'booking_id_in_input':
            req['input'] = {'booking_id': 1}

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_id_in_request',
            'booking_id_in_context',
            'booking_id_in_input',
            'no_booking_id',
        ],
    )
    async def test_extracted_booking_id(
        self,
        test_case,
    ):
        extractor = ExtractedBookingId()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()

        assert isinstance(result, ExtractedBookingIdProtocol)
        if test_case == 'no_booking_id':
            assert not result.booking_id
        else:
            assert result.booking_id == 1


@pytest.mark.asyncio
class TestExtractedBookingId_:
    @staticmethod
    def _get_intro_protocol(test_case):
        request_body = {'booking_id': 1}
        method = 'POST' if test_case != 'get_request' else 'GET'

        def json_():
            return {} if test_case == 'no_request_body' else request_body

        req = make_mocked_request(
            method,
            '/',
            match_info={'booking_id': 1} if test_case == 'get_request' else {},
        )

        if test_case != 'get_request':
            req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_request_body',
            'no_request_body',
            'get_request',
        ],
    )
    async def test_extracted_booking_id_(
        self,
        test_case,
    ):
        extractor = ExtractedBookingId_()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()

        assert isinstance(result, ExtractedBookingIdProtocol)
        assert bool(result.booking_id) == (test_case != 'no_request_body')


@pytest.mark.asyncio
class TestExtractedBookingTimeslots:
    @staticmethod
    def _get_intro_protocol(slots):
        booking_start = slots[0]
        booking_end = slots[1]
        req = make_mocked_request('POST', '/')
        req['booking_start'] = booking_start
        req['booking_end'] = booking_end
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'slots,expected_error',
        [
            # Valid booking slots
            (
                (
                    f'{BOOKING_START:%Y-%m-%d %H:%M}',
                    f'{BOOKING_END:%Y-%m-%d %H:%M}',
                ),
                not_raises(Exception),
            ),
            # Invalid slots - booking end is lower than booking start
            (
                (
                    f'{BOOKING_END:%Y-%m-%d %H:%M}',
                    f'{BOOKING_START:%Y-%m-%d %H:%M}',
                ),
                pytest.raises(JsonBadRequest),
            ),
        ],
    )
    async def test_extracted_booking_timeslots(self, slots, expected_error):
        extractor = ExtractedBookingTimeslots()

        input_protocol = self._get_intro_protocol(slots)
        extractor.input(input_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedBookingTimeslotsProtocol)
            assert result.booking_start
            assert result.booking_end


@pytest.mark.asyncio
class TestExtractedBookingCancellationFields:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('GET', '/')
        if test_case in (
            'cancellation_reason_provided',
            'only_updates_provided',
            'cancellation_reason_provided_with_opted_out_boolean',
        ):
            req['cancellation_reason'] = 'Cancellation reason'
            if (
                test_case
                == 'cancellation_reason_provided_with_opted_out_boolean'
            ):
                req['opted_out_as_prospect'] = True
            elif test_case == 'only_updates_provided':
                req['only_updates'] = True
        elif test_case == 'cancellation_reason_provided_with_injection':
            req['cancellation_reason'] = '<script>alert("test")</script>'
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('cancellation_reason_provided', not_raises(Exception)),
            ('only_updates_provided', not_raises(Exception)),
            (
                'cancellation_reason_provided_with_opted_out_boolean',
                not_raises(Exception),
            ),
            (
                'cancellation_reason_not_provided',
                pytest.raises(RequestDataError),
            ),
            (
                'cancellation_reason_provided_with_injection',
                pytest.raises(JsonBadRequest),
            ),
        ],
    )
    async def test_extracted_booking_cancellation_fields(
        self,
        test_case,
        expected_error,
    ):
        extractor = ExtractedBookingCancellationFields()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(
                result, ExtractedBookingCancellationFieldsProtocol
            )
            assert result.reason
            assert bool(result.opted_out_as_prospect) == (
                test_case
                == 'cancellation_reason_provided_with_opted_out_boolean'
            )
            assert bool(result.only_updates) == (
                test_case == 'only_updates_provided'
            )


@pytest.mark.asyncio
class TestExtractedBookingEditMode:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        if test_case == 'booking_edit_mode_empty':
            req['booking_edit_mode'] = {}
        elif test_case == 'booking_edit_mode_no_required_fields':
            req['booking_edit_mode'] = {'is_afterpay_requested': True}
        elif test_case == 'valid_booking_edit_mode_provided':
            req['booking_edit_mode'] = {
                'booking_id': 1,
            }
        elif test_case == 'valid_booking_edit_mode_provided_in_input':
            req['input'] = {
                'booking_edit_mode': {
                    'booking_id': 1,
                }
            }
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_edit_mode_provided', not_raises(Exception)),
            (
                'valid_booking_edit_mode_provided_in_input',
                not_raises(Exception),
            ),
            ('booking_edit_mode_not_provided', not_raises(Exception)),
            ('booking_edit_mode_empty', pytest.raises(JsonBadRequest)),
            (
                'booking_edit_mode_no_required_fields',
                pytest.raises(JsonBadRequest),
            ),
        ],
    )
    async def test_extracted_booking_edit_mode(
        self,
        test_case,
        expected_error,
    ):
        extractor = ExtractedBookingEditMode()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedBookingEditModeProtocol)

            if test_case in (
                'booking_edit_mode_not_provided',
                'booking_edit_mode_empty',
            ):
                assert not result.booking_edit_mode
            else:
                assert result.booking_edit_mode.booking_id == 1


@pytest.mark.asyncio
class TestExtractedBookingEditMode_:
    @staticmethod
    def _get_intro_protocol(test_case):
        request_body = {
            'booking_edit_mode': {
                'booking_id': 1,
            }
        }

        if test_case == 'booking_edit_mode_not_provided':
            request_body = {
                'space_id': 1,
            }
        elif test_case == 'empty_request_body':
            request_body = {}

        def json_():
            fields = request_body.copy()

            if test_case == 'booking_edit_mode_no_required_fields':
                fields = {
                    'booking_edit_mode': {
                        'space_id': 1,
                    }
                }
            return fields

        method = 'POST' if test_case != 'no_request_json' else 'GET'
        req = make_mocked_request(method, '/')

        if test_case != 'no_request_json':
            req.json = make_mocked_coro(json_())

        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_booking_edit_mode_provided', not_raises(Exception)),
            ('booking_edit_mode_not_provided', not_raises(Exception)),
            ('empty_request_body', pytest.raises(JsonBadRequest)),
            (
                'booking_edit_mode_no_required_fields',
                pytest.raises(JsonBadRequest),
            ),
            ('no_request_json', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_rest_extracted_booking_edit_mode(
        self, test_case, expected_error
    ):
        extractor = ExtractedBookingEditMode_()

        input_protocol = self._get_intro_protocol(test_case)
        extractor.input(input_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedBookingEditModeProtocol)

            if test_case == 'booking_edit_mode_not_provided':
                assert not result.booking_edit_mode
            else:
                assert result.booking_edit_mode.booking_id == 1


@pytest.mark.asyncio
class TestExtractedBookingOverviewFilter:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        if test_case == 'has_valid_dates':
            req['filters'] = {
                'date_start': '01-01-1970',
                'date_end': '01-02-1970',
            }
        elif test_case == 'date_start_missing':
            req['filters'] = {'date_end': '01-02-1970'}
        elif test_case == 'date_end_missing':
            req['filters'] = {'date_start': '01-01-1970'}
        elif test_case == 'invalid_date_format':
            req['filters'] = {
                'date_start': '01-01-1970',
                'date_end': 'invalid-date-format',
            }
        elif test_case == 'start_after_end':
            req['filters'] = {
                'date_start': '01-02-1970',
                'date_end': '01-01-1970',
            }

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_valid_dates', not_raises(Exception)),
            ('has_no_dates', not_raises(Exception)),
            ('date_start_missing', pytest.raises(JsonBadRequest)),
            ('date_end_missing', pytest.raises(JsonBadRequest)),
            ('invalid_date_format', pytest.raises(JsonBadRequest)),
            ('start_after_end', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_booking_overview_filter(
        self,
        expected_error,
        test_case,
    ):
        extractor = ExtractedBookingOverviewFilter()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()

            assert isinstance(result, ExtractedBookingOverviewFilterProtocol)
            assert (result.date_start is None) == (test_case == 'has_no_dates')
            assert (result.date_end is None) == (test_case == 'has_no_dates')
