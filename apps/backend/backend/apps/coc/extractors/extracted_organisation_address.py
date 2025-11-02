"""
backend.apps.coc.extractors.extracted_organisation_address
"""

from typing import Any, Dict


def extract_organisation_address(kvk_json: Dict[str, Any]) -> str:
    """
    Extract the organisation address from the KVK API response
    """

    addresses = kvk_json.get('_embedded', {}).get('hoofdvestiging', {}).get(
        'adressen', []  # `hoofdvestiging` == `head office`
    ) or kvk_json.get('_embedded', {}).get('eigenaar', {}).get(
        'adressen', []
    )  # `eigenaar` == `owner`
    sorted_addresses = sorted(
        addresses, key=lambda k: k['type'] == 'bezoekadres', reverse=True
    )  # legal address
    address = sorted_addresses[0] if sorted_addresses else {}

    full_address = address.get('volledigAdres', '')
    return full_address.strip()
