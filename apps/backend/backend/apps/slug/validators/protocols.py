"""
backend.apps.slug.validators.protocols
"""

from typing import Union, Dict, List, Any, Iterable

from pydantic import field_validator
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.slug.models import SlugModel
from backend.apps.space.models import SpaceModel
from backend.apps.venue.models import VenueModel
from backend.utils import exceptions


LEVELS_MAPPING = {
    0: False,
    1: False,
    2: (
        'venue_hash',
        'venue_slug',
    ),
    3: ('venue_hash', 'venue_slug', 'space_reference'),
}


def extract_slug_levels(slug: str) -> Dict[str, str]:
    """
    Split raw slug to the levels and zip with class attribute names
    """

    slug_split: List = [level for level in slug.split('/') if level]
    levels: Any = LEVELS_MAPPING.get(len(slug_split))

    if not levels:
        raise exceptions.RequestDataError(
            error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
            entity='slug',
            error_key='slug.not_enough_depth',
            error_text='Slug must contain at least two levels',
            error_meta={'slug': slug},
        )

    levels_zipped: Iterable[tuple] = zip(levels, slug_split)

    return {level[0]: level[1] for level in levels_zipped}


@dataclass
class SlugLevelsProtocol:
    """
    Step-component output data type
    """

    slug: Dict[str, str]

    @field_validator('slug')
    def validate_slug(cls, v: Dict[str, str]) -> SlugModel:  # noqa: B902
        """
        Validate slug
        """

        if not isinstance(v, dict):
            raise ValueError('Dict[str, str] required')

        levels = extract_slug_levels(v.get('slug', ''))

        return SlugModel(**levels)


@dataclass(config=ArbitraryValidationConfig)
class CompletedInstanceBySlugProtocol:
    """
    Step-component output data type
    """

    record: Union[SpaceModel, VenueModel]
