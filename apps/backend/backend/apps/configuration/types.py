"""
backend.apps.configuration.types
"""

import enum


class ConfigurationTypes(str, enum.Enum):
    """
    Space configuration types
    """

    BLOCK = 'BLOCK'
    U_SHAPE = 'U_SHAPE'
    THEATRE = 'THEATRE'
    CLASSROOM = 'CLASSROOM'
    CIRCLE = 'CIRCLE'
    OPEN_SPACE = 'OPEN_SPACE'
    COCKTAIL = 'COCKTAIL'
    INFORMAL = 'INFORMAL'
    BANQUET = 'BANQUET'
