"""
tests.test_get_message_template
"""

import pytest

from nats_node.mixins import HelperMixin
from template_engine.template_engine import TemplateEngine
from tests.conftest import not_raises


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'locale,event_type,event_name,expected_error',
    [
        # Correct EN locale, type is email
        ('en', 'email', 'order_paid', not_raises(Exception)),
        # Correct EN locale, type is sms
        ('en', 'sms', 'order_paid', not_raises(Exception)),
        # Correct NL locale, type is email
        ('nl', 'email', 'order_paid', not_raises(Exception)),
        # Correct NL locale, type is sms
        ('nl', 'sms', 'order_paid', not_raises(Exception)),
        # Locale in uppercase
        ('EN', 'email', 'order_paid', not_raises(Exception)),
        # Invalid locale
        ('FR', 'email', 'order_paid', pytest.raises(FileNotFoundError)),
        # Invalid event type (not email or sms)
        ('EN', 'x', 'order_paid', pytest.raises(ValueError)),
        # Invalid event name
        ('EN', 'email', 'undefined_event_name', pytest.raises(ValueError)),
        # No locale provided
        (None, 'email', 'undefined_event_name', pytest.raises(ValueError)),
        # No event type provided
        ('en', '', 'undefined_event_name', pytest.raises(ValueError)),
        # No event name provided
        ('en', 'email', None, pytest.raises(ValueError)),
    ],
)
async def test_get_message_template(locale, event_type, event_name, expected_error):
    with expected_error:
        template = await HelperMixin().get_locales_object(
            locale, event_type, event_name
        )

        assert isinstance(template, dict)
        assert template['title']


@pytest.mark.asyncio
class TestCustomEnvFilters:
    @pytest.mark.parametrize(
        'date_as_string', ['2021-11-27T12:25:46.372Z', '20211127 12:25:46']
    )
    async def test_make_date_string_readable(self, date_as_string):
        engine = TemplateEngine()

        formatted_date_string = engine._make_date_string_readable(date_as_string)
        assert formatted_date_string == '2021-11-27 12:25:46'
