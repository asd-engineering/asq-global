"""
backend.tests.translation.test_stores
"""

import deepl
import pytest

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.location.extractors.protocols import (
    ExtractedCitySeoProtocol,
)
from backend.apps.location.validators.models import CitySeoInputModel
from backend.apps.translation.stores.protocols import (
    TranslatedUserInputProtocol,
)
from backend.apps.translation.stores.translated_user_input import (
    TranslatedUserInput,
)
from backend.main import settings


@pytest.mark.asyncio
class TestTranslatedUserInput:
    @staticmethod
    def _get_extracted_locale_protocol(test_case):
        locale = LocaleType.NL

        if test_case == 'user_locale_is_not_dutch':
            locale = LocaleType.EN

        return ExtractedLocaleProtocol(locale=locale)

    @staticmethod
    def _get_extracted_city_details_protocol():
        city_details = {
            'city_id': 1,
            'h2': 'Test description',
            'h1': 'Test secondary title',
            'description': 'Test secondary description',
        }

        return ExtractedCitySeoProtocol(seo=CitySeoInputModel(**city_details))

    @pytest.mark.parametrize(
        'test_case',
        [
            'city_details_are_translated_to_english',
            'translator_key_is_missing',
            'translator_is_deactivated',
            'user_locale_is_not_dutch',
            'translator_raised_an_exception',
        ],
    )
    async def test_translated_user_input(
        self,
        mocked_deepl_client,  # conftest fixture
        test_case,
        monkeypatch,
    ):
        store = TranslatedUserInput()

        extracted_locale_protocol = self._get_extracted_locale_protocol(
            test_case
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_city_details_protocol = (
            self._get_extracted_city_details_protocol()
        )
        store.input(extracted_city_details_protocol)
        assert store.is_active()

        translator_key_copy = settings.DEEPL_AUTH_KEY
        translator_state_copy = settings.DEEPL_DISABLED
        if test_case == 'translator_key_is_missing':
            settings.DEEPL_AUTH_KEY = None
        elif test_case == 'translator_is_deactivated':
            settings.DEEPL_DISABLED = True
        elif test_case == 'translator_raised_an_exception':

            def _patched_translate(*args, **kwargs):
                raise ValueError

            monkeypatch.setattr(
                deepl.Translator,
                'translate_text',
                _patched_translate,
                raising=False,
            )

        result = await store.output()
        assert isinstance(result, TranslatedUserInputProtocol)

        if test_case == 'city_details_are_translated_to_english':
            assert result.translations['h2'] == 'Test'
            assert result.translations['h1'] == 'Test'
            assert result.translations['description'] == 'Test'
        else:
            assert not result.translations

        # restore translator key
        if test_case == 'translator_key_is_missing':
            settings.DEEPL_AUTH_KEY = translator_key_copy
        elif test_case == 'translator_is_deactivated':
            settings.DEEPL_DISABLED = translator_state_copy
