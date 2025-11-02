"""
backend.apps.venue_tag.models
"""

from backend.apps.tag.models import TagModel


class VenueTagModel(TagModel):
    """
    Venue tag pydantic validation model
    """

    is_active: bool
