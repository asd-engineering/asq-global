"""
backend.apps.feature.types
"""

import enum


class FeatureTypes(str, enum.Enum):
    """
    Feature types
    """

    VENUE = 'VENUE'
    SPACE = 'SPACE'
    GLOBAL = 'GLOBAL'


FEATURE_TYPES = [field.value for field in FeatureTypes]
