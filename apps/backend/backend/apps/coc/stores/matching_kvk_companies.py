"""
backend.apps.coc.stores.matching_kvk_companies
"""

import urllib.parse
from _socket import AF_INET
from typing import Any, Dict

from aiohttp import ClientError, ClientSession, TCPConnector

from backend.apps.coc.extractors.protocols import ExtractedCompanyNameProtocol
from backend.apps.coc.models import CompanyModel
from backend.apps.coc.stores.protocols import MatchingKvKCompaniesProtocol
from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.requests_mocks import MOCKED_KVK_SEARCH


class MatchingKvKCompany(Flowable):
    """
    ExtractedCompanyNameProtocol
     -> ( MatchingKvKCompany ) -> MatchingKvKCompaniesProtocol
    """

    # Inputs
    _extracted_company_name: ExtractedCompanyNameProtocol

    async def output(self) -> MatchingKvKCompaniesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        extracted_name_or_kvk_number = (
            self._extracted_company_name.company_name
        )
        kvk_response = await self._get_matching_kvk_results(
            extracted_name_or_kvk_number
        )

        try:
            suggested_companies = kvk_response.get('resultaten', [])
            companies = [
                {
                    'legal_name': company.get('naam'),
                    'coc_number': company.get('kvkNummer'),
                    'address': company.get('adres', {})
                    .get('binnenlandsAdres', {})
                    .get('plaats'),
                }
                for company in suggested_companies
            ]

            result = []
            for company in companies:
                if company['coc_number'] in (i['coc_number'] for i in result):
                    continue
                result.append(company)
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                entity=self.__class__.__name__,
                error_key='company_name.not_valid',
                error_text=str(exc),
                error_meta={
                    'extracted_name_or_kvk_number': extracted_name_or_kvk_number
                },
            ) from exc

        filtered_result = list(
            filter(
                lambda company: company.get('legal_name') is not None, result
            )
        )
        return MatchingKvKCompaniesProtocol(
            kvk_companies=[
                CompanyModel(**result) for result in filtered_result
            ]
        )

    async def _get_matching_kvk_results(
        self, extracted_request: str
    ) -> Dict[str, Any]:
        """
        Make a GET request to KvK API to search for all the matching company names
        against the provided name.

        Request query example: https://api.kvk.nl/api/v2/zoeken?naam={company_name}&user_key={kvk_api_key}
        Request query example: https://api.kvk.nl/api/v2/zoeken?kvkNummer={kvk_number}&user_key={kvk_api_key}
        Response example:
        {
            "pagina": 1,
            "resultatenPerPagina": 10,
            "totaal": 1,
            "resultaten": [
                {
                    "kvkNummer": "71620850",
                    "vestigingsnummer": "000039794172",
                    "naam": "ASQ Global B.V.",
                    "adres": {
                        "binnenlandsAdres": {
                            "type": "bezoekadres",
                            "straatnaam": "Stadhouderskade",
                            "plaats": "Amsterdam"
                        }
                    },
                    "type": "hoofdvestiging",
                    "links": [
                        {
                            "rel": "basisprofiel",
                            "href": "https://api.kvk.nl/api/v1/basisprofielen/71620850"
                        },
                        {
                            "rel": "vestigingsprofiel",
                            "href": "https://api.kvk.nl/api/v1/vestigingsprofielen/000039794172"
                        }
                    ]
                }
            ],
            "links": [
                {
                    "rel": "self",
                    "href": "https://api.kvk.nl/api/v2/zoeken?kvknummer=71620850&pagina=1&resultatenperpagina=10"
                }
            ]
        }
        """

        url_safe_request = urllib.parse.quote_plus(extracted_request)
        is_kvk_number = url_safe_request.isdigit()

        search_types = settings.KVK_SEARCH_TYPES
        search_type = search_types[1] if is_kvk_number else search_types[0]

        url = (
            f'{settings.KVK_API_URL_V2}{settings.KVK_SEARCH_RESOURCE_NAME}?{search_type}={url_safe_request}&'
            f'user_key={settings.KVK_API_USER_KEY}'
        )

        if settings.MOCK_KVK_SUGGEST:
            return MOCKED_KVK_SEARCH

        async with ClientSession(
            connector=TCPConnector(
                use_dns_cache=True, family=AF_INET, verify_ssl=False
            ),
        ) as _session:
            try:
                async with _session.get(url) as _response:
                    if _response.headers.get('Content-type') in (
                        'application/json',
                        'application/hal+json',
                        'application/json;charset=utf-8',
                    ):
                        res_json = await _response.json()
                    else:
                        error_text = await _response.text()
                        logger.error(error_text)
                        raise exceptions.JsonBadRequest(
                            error_type=exceptions.ErrorTypes.VALIDATION,
                            entity=self.__class__.__name__,
                            error_text=error_text,
                        )
            except ClientError as exc:
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
        return res_json
