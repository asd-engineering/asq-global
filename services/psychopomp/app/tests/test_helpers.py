"""
app.tests.test_helpers
"""

import pytest

from app.helpers.event_tree import EventTree
from app.helpers.put_masks import (
    _hide_links,
    _hide_emails,
    _hide_phone_numbers,
    put_masks,
)


@pytest.mark.asyncio
class TestEventTree:
    async def test_event_tree(self):
        # single branch tree
        tree = EventTree()
        tree[1] = 2
        assert tree[1] == 2

        # multibranch tree
        tree = EventTree()
        tree[1][2] = 3
        assert tree[1][2] == 3

        # multibranch tree with specific value type (list)
        tree = EventTree(key_defaults={2: list})
        tree[1][2].append(3)
        assert isinstance(tree[1][2], list)
        assert tree[1][2][0] == 3

        # multibranch tree with specific value type (str)
        tree = EventTree(key_defaults={2: str})
        tree[1][2] += 'a'
        assert isinstance(tree[1][2], str)
        assert tree[1][2] == 'a'

        # PITFALL! misspelled key name stays in the tree
        tree = EventTree()
        tree['foo']['bar'] = 'baz'
        baz = tree['foo']['bad']

        with pytest.raises(AssertionError):
            assert baz == 'baz'

        assert isinstance(tree['foo']['bad'], EventTree)


@pytest.mark.asyncio
class TestPutMasks:
    @pytest.mark.parametrize(
        'input_message,output_message',
        [
            # FTP link
            ('ftp://asq.global', 'ftp:***********'),
            # Link without protocol
            ('asq.global', 'weme*****'),
            # Single link in text
            (
                'Test message is available at https://asq.global',
                'Test message is available at http*************',
            ),
            # Many links in text
            (
                'Test message is available at https://asq.global and https://dev.asq.global',
                'Test message is available at http************* and http*******************',
            ),
            # Short link
            ('a.nl', 'a.nl'),
            # No link in text
            ('Just text', 'Just text'),
        ],
    )
    async def test_hide_links(self, input_message, output_message):
        assert _hide_links(input_message) == output_message

    @pytest.mark.parametrize(
        'input_message,output_message',
        [
            # Just email in text
            ('admin@asq.global', 'a****@********l'),
            # Email in text
            ('Test email is admin@asq.global', 'Test email is a****@********l'),
            # Many emails in text
            (
                'Let me share my first email admin@asq.global, second is admin1@asq.global',
                'Let me share my first email a****@********l, second is a*****@********l',
            ),
            # Short name
            ('a@asq.global', 'a@********l'),
            # Short email
            ('a@w.nl', 'a@***l'),
            # No email in text
            ('Just text', 'Just text'),
            # @ symbol but not email
            ('@some_tag', '@some_tag'),
        ],
    )
    async def test_hide_emails(self, input_message, output_message):
        assert _hide_emails(input_message) == output_message

    @pytest.mark.parametrize(
        'input_message,output_message',
        [
            # Just phone in text
            ('+31641302484', '+316********'),
            # Phone number in local format
            ('0641302484', '0641******'),
            # Phone number in text
            (
                'Let me share my phone number 0641302484',
                'Let me share my phone number 0641******',
            ),
            # Phone number in local format with spaces
            ('06 41302484', '06 4*******'),
            # International phone number (not NL)
            ('+380506267567', '+380*********'),
            # No phone number in text
            ('Just text', 'Just text'),
        ],
    )
    async def test_hide_phone_numbers(self, input_message, output_message):
        assert _hide_phone_numbers(input_message) == output_message

    @pytest.mark.parametrize(
        'input_message,output_message',
        [
            (
                'Test message with link: https://asq.global, email: admin@asq.global and phone: 0641302484',
                'Test message with link: http*************, email: a****@********l and phone: 0641******',
            ),
        ],
    )
    async def test_put_masks(self, input_message, output_message):
        assert put_masks(input_message) == output_message
