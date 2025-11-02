"""
backend.apps.invoice.extractors.protocols
"""

from pydantic.dataclasses import dataclass


@dataclass
class ExtractedInvoiceIdProtocol:
    """
    Step-component output type
    """

    invoice_id: str
