"""
backend.apps.coc.stores.specific_coc
"""

from _socket import AF_INET
from typing import Any, Dict

from aiohttp import ClientError, ClientSession, TCPConnector
from buildpg import funcs, Values

from backend.apps.coc.extractors.protocols import ExtractedKvkIdProtocol
from backend.apps.coc.models import CoCModel
from backend.apps.coc.stores.protocols import CocDataProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.requests_mocks import MOCKED_KVK_PROFILES


class SpecificCocData(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedKvkIdProtocol -> ( SpecificCocData ) -> CocDataProtocol
    """

    SQL_FILE_PATH: str = 'apps/coc/queries/specific_coc_data.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_kvk_id: ExtractedKvkIdProtocol

    async def output(self) -> CocDataProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = await self._prepare_sql_values()

        try:
            coc_record = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if coc_record is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'kvk_id': self._extracted_kvk_id.kvk_id},
                )
            return CocDataProtocol(coc_data=CoCModel(**coc_record))

    async def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        kvk_response = await self._get_kvk_response(
            self._extracted_kvk_id.kvk_id
        )

        fields_data = {
            'coc': funcs.cast(self._extracted_kvk_id.kvk_id, 'varchar'),
            'coc_json': funcs.cast(kvk_response, 'jsonb'),
        }
        values = Values(**fields_data)

        return {
            'values': values,
        }

    async def _get_kvk_response(self, kvk_id: str) -> Dict[str, Any]:
        """
        Search for the company details by the KvK number provided.

        Example of the KVK API response:
        {
            "kvkNummer": "71620850",
            "indNonMailing": "Nee",
            "naam": "ASQ Global B.V.",
            "formeleRegistratiedatum": "20180511",
            "materieleRegistratie": {
                "datumAanvang": "20180509"
            },
            "totaalWerkzamePersonen": 0,
            "statutaireNaam": "ASQ Global B.V.",
            "handelsnamen": [
                {
                    "naam": "ASQ Global B.V.",
                    "volgorde": 0
                }
            ],
            "sbiActiviteiten": [
                {
                    "sbiCode": "6312",
                    "sbiOmschrijving": "Webportals",
                    "indHoofdactiviteit": "Ja"
                },
                {
                    "sbiCode": "70102",
                    "sbiOmschrijving": "Holdings (geen financiële)",
                    "indHoofdactiviteit": "Nee"
                }
            ],
            "links": [
                {
                    "rel": "self",
                    "href": "https://api.kvk.nl/api/v1/basisprofielen/71620850"
                },
                {
                    "rel": "vestigingen",
                    "href": "https://api.kvk.nl/api/v1/basisprofielen/71620850/vestigingen"
                }
            ],
            "_embedded": {
                "hoofdvestiging": {
                    "vestigingsnummer": "000039794172",
                    "kvkNummer": "71620850",
                    "formeleRegistratiedatum": "20180511",
                    "materieleRegistratie": {
                        "datumAanvang": "20180509"
                    },
                    "eersteHandelsnaam": "ASQ Global B.V.",
                    "indHoofdvestiging": "Ja",
                    "indCommercieleVestiging": "Ja",
                    "totaalWerkzamePersonen": 0,
                    "adressen": [
                        {
                            "type": "bezoekadres",
                            "indAfgeschermd": "Nee",
                            "volledigAdres": "Stadhouderskade 60 Unit 11 1072AC Amsterdam",
                            "straatnaam": "Stadhouderskade",
                            "huisnummer": 60,
                            "toevoegingAdres": "Unit 11",
                            "postcode": "1072AC",
                            "plaats": "Amsterdam",
                            "land": "Nederland"
                        }
                    ],
                    "links": [
                        {
                            "rel": "self",
                            "href": "https://api.kvk.nl/api/v1/basisprofielen/71620850/hoofdvestiging"
                        },
                        {
                            "rel": "vestigingen",
                            "href": "https://api.kvk.nl/api/v1/basisprofielen/71620850/vestigingen"
                        },
                        {
                            "rel": "basisprofiel",
                            "href": "https://api.kvk.nl/api/v1/basisprofielen/71620850"
                        },
                        {
                            "rel": "vestigingsprofiel",
                            "href": "https://api.kvk.nl/api/v1/vestigingsprofielen/000039794172"
                        }
                    ]
                },
                "eigenaar": {
                    "rsin": "858786692",
                    "rechtsvorm": "Besloten Vennootschap",
                    "uitgebreideRechtsvorm": "Besloten Vennootschap",
                    "links": [
                        {
                            "rel": "self",
                            "href": "https://api.kvk.nl/api/v1/basisprofielen/71620850/eigenaar"
                        },
                        {
                            "rel": "basisprofiel",
                            "href": "https://api.kvk.nl/api/v1/basisprofielen/71620850"
                        }
                    ]
                }
            }
        }
        """

        url = (
            f'{settings.KVK_API_URL_V1}{settings.KVK_PROFILE_RESOURCE_NAME}/{kvk_id}?'
            f'user_key={settings.KVK_API_USER_KEY}'
        )

        if settings.MOCK_KVK_SUGGEST:
            return MOCKED_KVK_PROFILES[kvk_id]

        async with ClientSession(
            connector=TCPConnector(
                use_dns_cache=True, family=AF_INET, verify_ssl=False
            ),
        ) as _session:
            try:
                async with _session.get(url) as _response:
                    # KVK API success response has `application/json;charset=utf-8` Content-type header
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
