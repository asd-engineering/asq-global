"""
backend.apps.team.extractors.protocols
"""

from typing import List

from pydantic import EmailStr
from pydantic.dataclasses import dataclass


@dataclass
class ExtractedEmailProtocol:
    """
    Step-component output type
    """

    email: EmailStr


@dataclass
class ExtractedEmailsProtocol:
    """
    Step-component output type
    """

    emails: List[EmailStr]
