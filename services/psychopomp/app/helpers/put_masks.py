"""
app.helpers.put_masks
"""

import re

import phonenumbers


def put_masks(message: str) -> str:
    """
    Hide sensitive information in the chat message under the masks.
    Sensitive information is:
    - phone numbers
    - emails
    - URL links
    - tags of the social media (started with @).

    Sensitive information is partially hidden under the asterisks.

    Example:
    User has shared a phone number is the chat.
    Message is `Hi! My number is +380500000000. Call me.`

    Output is: `Hi! My number is +3805********. Call me.`

    Same goes for emails: `alex@asq.global` becomes `a***@********l`
    And URL links: `https://asq.global` becomes `http************`
    """

    message = _hide_phone_numbers(message)
    message = _hide_emails(message)
    message = _hide_links(message)

    return message


def _hide_phone_numbers(message: str) -> str:
    """
    Find phone numbers in the string and partially hide its digits (only the first 3 digits are shown).

    https://github.com/daviddrysdale/python-phonenumbers
    """

    for match in phonenumbers.PhoneNumberMatcher(message, 'NL'):
        raw_phone_number = match.raw_string

        message = message.replace(
            str(raw_phone_number),
            f'{raw_phone_number[:4]}{"*" * len(raw_phone_number[4:])}',
        )

    return message


def _hide_emails(message: str) -> str:
    """
    Find emails in the string and partially hide letters.
    """

    def _add_asterisks(email: re.Match) -> str:
        """
        Replace letters with asterisks, except first and last letter of the email address.
        Input: alex@asq.global
        Output: a***@********l
        """

        name, domain = email[0].split('@')

        return f'{name[0]}{"*" * len(name[1:])}@{"*" * len(domain[:-1])}{domain[-1]}'

    return re.sub(
        r'([a-zA-Z\d._-]+@[a-zA-Z\d._-]+\.[a-zA-Z\d_-]+)',
        lambda pat: _add_asterisks(pat),
        message,
    )


def _hide_links(message: str) -> str:
    """
    Find URL links in the string and partially hide letters.
    """

    def _add_asterisks(link: re.Match) -> str:
        """
        Replace letters in URL with asterisks, except first letter.
        Input: https://asq.global
        Output: https://w*******
        """

        link = link[0]
        return f'{link[:4]}{"*" * len(link[4:])}'

    return re.sub(
        r'(?:(?:https?|ftp):\/\/)?[\w/\-?=%.]+\.[\w/\-&?=%.]+',
        lambda pat: _add_asterisks(pat),
        message,
    )
