"""
backend.utils.i18n.translator
"""

import json
from pathlib import Path
from typing import Any

from dotty_dict import dotty


memoization_dict = {}


def t(locale: str, file_name: str, key: str) -> Any:
    """
    Get translations from the localization files.
    """

    if not all([locale, file_name, key]):
        return None

    locale = locale.lower()
    path = (
        Path(__file__).resolve().parent.parent.parent
        / 'locales'
        / locale
        / f'{locale}.{file_name}.json'
    )
    if not (path.exists() and path.is_file()):
        return None

    try:
        dotted_translations = memoization_dict[f'{locale}.{file_name}']
    except KeyError:
        with open(path) as json_file:
            translations = json.load(json_file)
            dotted_translations = dotty(translations)
            memoization_dict[f'{locale}.{file_name}'] = dotted_translations

    try:
        translated_result = dotted_translations[key]
    except Exception:
        # no such key in the translations map
        translated_result = None
    return translated_result
