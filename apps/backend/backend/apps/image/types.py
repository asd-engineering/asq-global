"""
backend.apps.image.types
"""

import enum


class ImageEntityTypes(str, enum.Enum):
    """
    Types of the image entities
    """

    ACCOUNT = 'ACCOUNT'  # user avatar
    FEEDBACK = 'FEEDBACK'  # user avatar for feedbacks
    ORGANISATION = 'ORGANISATION'  # organisation logo
    SPACE = 'SPACE'
    VENUE = 'VENUE'
