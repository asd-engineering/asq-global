"""
backend.utils.string_sanitizer
"""

from html_sanitizer import Sanitizer


class StringSanitizer(Sanitizer):
    """
    Patched version of the html_sanitizer.Sanitizer
    """

    def sanitize(self, html):
        """
        Get the sanitized string from the parent method and restored '&' symbols.
        """

        sanitized_string = super().sanitize(html)
        return sanitized_string.replace('&amp;', '&')
