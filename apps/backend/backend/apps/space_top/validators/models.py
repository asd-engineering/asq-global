"""
backend.apps.space_top.validators.models
"""

from pydantic import BaseModel, PositiveInt


class SpaceTopUpdateModel(BaseModel):
    """
    Pydantic validation model for the space top update.
    """

    space_id: PositiveInt
    rank: int
