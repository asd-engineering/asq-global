"""
backend.apps.organisation_reliability_rating.models
"""

from pydantic import BaseModel, PositiveInt, Field


class OrganisationRatingModel(BaseModel):
    """
    Organisation pydantic validation model
    """

    organisation_id: PositiveInt
    score: int = Field(ge=0, le=10)
