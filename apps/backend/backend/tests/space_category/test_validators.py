"""
backend.tests.space_category.test_validators
"""

import pytest
from pydantic import ValidationError

from backend.apps.space_category.extractors.protocols import (
    ExtractedSpaceCategoriesFieldsProtocol,
)
from backend.apps.space_category.validators.valid_space_categories_fields import (
    ValidSpaceCategoriesFields,
)
from backend.apps.space_category.validators.protocols import (
    ValidSpaceCategoriesFieldsProtocol,
)
from backend.tests.conftest import not_raises


SPACE_CATEGORIES_INPUT = [
    {'category_id': 1, 'has_mandatory': True},
    {'category_id': 2, 'has_mandatory': False},
]


@pytest.mark.asyncio
class TestValidSpaceCategoriesFields:
    @staticmethod
    def _get_extracted_space_categories_protocol(is_valid):
        fields = SPACE_CATEGORIES_INPUT.copy()

        if not is_valid:
            fields[0].pop('has_mandatory', None)
        return ExtractedSpaceCategoriesFieldsProtocol(
            space_category_fields=fields
        )

    @pytest.mark.parametrize(
        'is_valid,expected_error',
        [
            (True, not_raises(ValidationError)),
            (False, pytest.raises(ValidationError)),
        ],
    )
    async def test_valid_space_categories_fields(
        self, is_valid, expected_error
    ):
        validator = ValidSpaceCategoriesFields()

        extracted_space_categories_protocol = (
            self._get_extracted_space_categories_protocol(is_valid)
        )
        validator.input(extracted_space_categories_protocol)
        assert validator.is_active()

        with expected_error:
            result = await validator.output()
            assert isinstance(result, ValidSpaceCategoriesFieldsProtocol)
            assert result.space_category_fields
