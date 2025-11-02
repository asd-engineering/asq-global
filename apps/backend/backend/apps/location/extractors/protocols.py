"""
backend.apps.location.extractors.protocols
"""


import contextlib
from typing import Optional

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.location.types import LocationType
from backend.apps.location.validators.models import CitySeoInputModel


@dataclass
class ExtractedSeoEntityTypeProtocol:
    """
    Step-component output type
    """

    seo_entity_type: LocationType
    show_all: Optional[bool] = False


@dataclass
class ExtractedSeoEntitySlugProtocol:
    """
    Step-component output type
    """

    slug: str  # order matters, this field must be first to pass validation
    region_slug: Optional[str] = None
    city_slug: Optional[str] = None

    def __post_init__(self):
        """
        Set region_slug field based on the slug provided.

        If SEO region slug is provided -> '/noord-holland' -> ['', 'noord-holland'],
        else if SEO city slug is provided -> `/noord-holland/amsterdam' -> ['', 'noord-holland', 'amsterdam']
        """

        # remove trailing slash from slug
        self.slug = self.slug.rstrip('/')

        slug_split = self.slug.split('/')

        try:
            self.region_slug = slug_split[1]
        except IndexError as exc:
            raise ValueError('Not valid slug format') from exc

        if not self.region_slug:
            raise ValueError('Region slug must not be empty')

        with contextlib.suppress(IndexError):
            city_slug = slug_split[2]
            self.city_slug = city_slug or None


@dataclass
class ExtractedCitySeoProtocol:
    """
    Step-component output type
    """

    seo: CitySeoInputModel


@dataclass
class ExtractedLocationIdProtocol:
    """
    Step-component output type
    """

    location_id: PositiveInt
