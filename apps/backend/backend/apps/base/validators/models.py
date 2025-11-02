"""
backend.apps.base.validators.models
"""

from typing import Optional

from pydantic import BaseModel, field_validator

from backend.main import settings


class PaginationModel(BaseModel):
    """
    Pagination validation model
    """

    page: Optional[int] = None
    size: Optional[int] = None
    is_enabled: Optional[bool] = None

    @field_validator('page')
    def set_default_page(cls, v: int) -> int:  # noqa: B902
        """
        Set default page number if not provided
        """

        return v if v else 1

    @field_validator('size')
    def set_default_size(cls, v: int) -> int:  # noqa: B902
        """
        Set default page size if not provided
        """

        return v if v else settings.PAGINATION_DEFAULT_PAGE_SIZE
