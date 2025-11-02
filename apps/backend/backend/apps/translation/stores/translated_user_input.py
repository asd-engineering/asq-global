"""
backend.apps.translation.stores.translated_user_input
"""

from typing import Optional, Any, Dict

import deepl

from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedCitySeoProtocol,
)
from backend.apps.account.types import LocaleType
from backend.apps.translation.stores.protocols import (
    TranslatedUserInputProtocol,
)
from backend.main import settings, logger
from backend.reflow import Flowable


class TranslatedUserInput(Flowable):
    """
    ExtractedCitySeoProtocol |
    ExtractedLocaleProtocol -> (
        TranslatedUserInput
    ) -> TranslatedUserInputProtocol
    """

    # Inputs
    _extracted_city_seo: ExtractedCitySeoProtocol
    _extracted_locale: ExtractedLocaleProtocol

    # States
    _translator: deepl.Translator
    _translations: Dict[str, Any]

    async def output(self) -> TranslatedUserInputProtocol:
        """
        Producing strongly typed output for other step-components
        """

        locale = self._extracted_locale.locale
        translator_auth_key = settings.DEEPL_AUTH_KEY

        if (
            not translator_auth_key
            or settings.DEEPL_DISABLED
            or locale != LocaleType.NL
        ):
            return TranslatedUserInputProtocol(translations={})

        self._translator = deepl.Translator(auth_key=translator_auth_key)
        self._translations = {}

        city_seo = self._extracted_city_seo.seo

        to_be_translated = {
            'h2': city_seo.h2,
            'h1': city_seo.h1,
            'description': city_seo.description,
        }

        for key, value in to_be_translated.items():
            self._add_translation(
                key=key,
                translated_text=self._translate(value),
            )

        return TranslatedUserInputProtocol(translations=self._translations)

    def _add_translation(self, key: str, translated_text: Optional[str]):
        """
        Add translated text to the translations list.
        """

        if translated_text:
            self._translations[key] = translated_text

    def _translate(
        self, text: Optional[str], target_language: str = 'EN-US'
    ) -> Optional[str]:
        """
        Translate text into a target language.
        """

        translated_text = None

        if text:
            try:
                translation = self._translator.translate_text(
                    text,
                    target_lang=target_language,
                    tag_handling='html',
                )
                translated_text = translation.text
            except Exception as exc:
                logger.warning(
                    f'DeepL translations failed at {self.__class__.__name__}'
                )
                logger.warning(str(exc))
                translated_text = None

        return translated_text
