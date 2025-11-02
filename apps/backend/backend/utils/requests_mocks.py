"""
backend.utils.requests_mocks
"""

from __future__ import annotations

import json
import http
from typing import Optional

import aiohttp
from aiohttp import web

from backend.main import logger


def get_mocked_bluem_response() -> bytes:
    logger.warning('Mocked IBAN requested')
    return (
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><IBANCheckInterface mode="direct" senderID="S1284" '
        b'version="1.0" createDateTime="2020-12-26T15:18:57.127Z" messageCount="1" type="TransactionResponse">'
        b'<IBANCheckTransactionResponse entranceCode="S128420201226151857087"><IBAN>NL59INGB0008513909</IBAN>'
        b'<AssumedName>rentoffice &amp; Co</AssumedName><DebtorReference>27</DebtorReference><IBANCheckResult>'
        b'<IBANResult>KNOWN</IBANResult><NameResult>MISTYPED</NameResult>'
        b'<SuggestedName>96 VASTGOED Ciphix.OZBILGINER.TD</SuggestedName><AccountStatus>ACTIVE</AccountStatus>'
        b'</IBANCheckResult><AccountDetails><AccountType>ORGANISATION</AccountType>'
        b'<IsJointAccount>false</IsJointAccount><NumberOfAccountHolders>1</NumberOfAccountHolders>'
        b'<CountryName>Netherlands</CountryName></AccountDetails></IBANCheckTransactionResponse></IBANCheckInterface>'
    )


class MockServerMeta(type):
    """
    Metaclass for MockServer
    """

    _instance: Optional[MockServer] = None

    def __call__(self) -> MockServer:  # type: ignore # noqa: B902
        if self._instance is None:
            self._instance = super().__call__()
        return self._instance


class MockServer(metaclass=MockServerMeta):
    """
    Dummy server running on localhost for mocking external API calls.
    """

    _app: Optional[web.Application] = None
    _site: Optional[web.TCPSite] = None

    async def init(self) -> None:
        """
        Start dummy server on localhost for mocking external APIs
        """

        self._app = web.Application()

        # https://api.postmarkapp.com/
        self._app.router.add_route(
            'POST',
            '/email',
            self.mocked_postmark_response,
        )

        runner = aiohttp.web.AppRunner(self._app)
        await runner.setup()
        self._site = aiohttp.web.TCPSite(runner, host='127.0.0.1', port=8090)
        await self._site.start()

        logger.debug('Starting mock server')

    async def stop(self) -> None:
        """
        Stop and shutdown mock server
        """
        await self._site.stop()

        logger.debug('Destroying mock server')

    @staticmethod
    async def mocked_postmark_response(
        request: web.Request,
    ) -> web.Response:
        """
        Mock the Postmark API response. Instead of sending email just show it in the console.
        """

        message = await request.model_dump_json()

        logger.info(message)

        return web.Response(
            status=http.HTTPStatus.OK.value, body=json.dumps(message)
        )


MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST = [
    {
        'description': 'Nieuwe Keizersgracht 1A, Amsterdam, Netherlands',
        'matched_substrings': [
            {'length': 20, 'offset': 0},
            {'length': 2, 'offset': 21},
            {'length': 9, 'offset': 25},
        ],
        'place_id': 'ChIJm9tMy5cJxkcRTvmesU7WPaM',
        'reference': 'ChIJm9tMy5cJxkcRTvmesU7WPaM',
        'structured_formatting': {
            'main_text': 'Nieuwe Keizersgracht 1A',
            'main_text_matched_substrings': [
                {'length': 20, 'offset': 0},
                {'length': 2, 'offset': 21},
            ],
            'secondary_text': 'Amsterdam, Netherlands',
            'secondary_text_matched_substrings': [{'length': 9, 'offset': 0}],
        },
        'terms': [
            {'offset': 0, 'value': 'Nieuwe Keizersgracht'},
            {'offset': 21, 'value': '1A'},
            {'offset': 25, 'value': 'Amsterdam'},
            {'offset': 36, 'value': 'Netherlands'},
        ],
        'types': ['premise', 'geocode'],
    },
    {
        'description': 'Amsterdam, Netherlands',
        'matched_substrings': [
            {'length': 6, 'offset': 0},
        ],
        'place_id': 'ChIJVXealLU_xkcRja_At0z9AGY',
        'reference': 'ChIJVXealLU_xkcRja_At0z9AGY',
        'structured_formatting': {
            'main_text': 'Amsterdam',
            'main_text_matched_substrings': [
                {'length': 6, 'offset': 0},
            ],
            'secondary_text': 'Netherlands',
        },
        'terms': [
            {'offset': 0, 'value': 'Amsterdam'},
            {'offset': 11, 'value': 'Netherlands'},
        ],
        'types': ['locality', 'political', 'geocode'],
    },
    {
        'description': 'Stationsplein 2, Amsterdam, Netherlands',
        'matched_substrings': [
            {'length': 6, 'offset': 0},
        ],
        'place_id': 'ChIJdan7FLcJxkcRQrwvoy3DwiM',
        'reference': 'ChIJdan7FLcJxkcRQrwvoy3DwiM',
        'structured_formatting': {
            'main_text': 'Amsterdam Centraal',
            'main_text_matched_substrings': [
                {'length': 6, 'offset': 0},
            ],
            'secondary_text': 'Stationsplein, Amsterdam, Netherlands',
        },
        'terms': [
            {'offset': 0, 'value': 'Amsterdam Centraal'},
            {'offset': 20, 'value': 'Stationsplein'},
            {'offset': 35, 'value': 'Amsterdam'},
            {'offset': 46, 'value': 'Netherlands'},
        ],
        'types': ['premise', 'geocode'],
    },
]


MOCKED_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE = {
    'candidates': [{'place_id': 'ChIJm9tMy5cJxkcRTvmesU7WPaM'}],
    'status': 'OK',
}

MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE = {
    'html_attributions': [],
    'result': {
        'address_components': [
            {
                'long_name': '1A',
                'short_name': '1A',
                'types': ['street_number'],
            },
            {
                'long_name': 'Nieuwe Keizersgracht',
                'short_name': 'Nieuwe Keizersgracht',
                'types': ['route'],
            },
            {
                'long_name': 'Amsterdam-Centrum',
                'short_name': 'Amsterdam-Centrum',
                'types': ['sublocality_level_1', 'sublocality', 'political'],
            },
            {
                'long_name': 'Amsterdam',
                'short_name': 'Amsterdam',
                'types': ['locality', 'political'],
            },
            {
                'long_name': 'Amsterdam',
                'short_name': 'Amsterdam',
                'types': ['administrative_area_level_2', 'political'],
            },
            {
                'long_name': 'Noord-Holland',
                'short_name': 'NH',
                'types': ['administrative_area_level_1', 'political'],
            },
            {
                'long_name': 'Netherlands',
                'short_name': 'NL',
                'types': ['country', 'political'],
            },
            {
                'long_name': '1018 DR',
                'short_name': '1018 DR',
                'types': ['postal_code'],
            },
        ],
        'formatted_address': 'Nieuwe Keizersgracht 1A, 1018 DR Amsterdam, Netherlands',
        'geometry': {
            'location': {'lat': 52.3652546, 'lng': 4.904195200000001},
            'viewport': {
                'northeast': {
                    'lat': 52.36654378029151,
                    'lng': 4.905574130291503,
                },
                'southwest': {
                    'lat': 52.36384581970851,
                    'lng': 4.902876169708499,
                },
            },
        },
        'place_id': 'ChIJm9tMy5cJxkcRTvmesU7WPaM',
    },
    'status': 'OK',
}

MOCKED_KVK_PROFILES = {
    '71620850': {
        'kvkNummer': '71620850',
        'indNonMailing': 'Nee',
        'naam': 'ASQ Global B.V.',
        'formeleRegistratiedatum': '20180511',
        'materieleRegistratie': {'datumAanvang': '20180509'},
        'totaalWerkzamePersonen': 0,
        'statutaireNaam': 'ASQ Global B.V.',
        'handelsnamen': [{'naam': 'ASQ Global B.V.', 'volgorde': 0}],
        'sbiActiviteiten': [
            {
                'sbiCode': '6312',
                'sbiOmschrijving': 'Webportals',
                'indHoofdactiviteit': 'Ja',
            },
            {
                'sbiCode': '70102',
                'sbiOmschrijving': 'Holdings (geen financiële)',
                'indHoofdactiviteit': 'Nee',
            },
        ],
        'links': [
            {
                'rel': 'self',
                'href': 'https://api.kvk.nl/api/v1/basisprofielen/71620850',
            },
            {
                'rel': 'vestigingen',
                'href': 'https://api.kvk.nl/api/v1/basisprofielen/71620850/vestigingen',
            },
        ],
        '_embedded': {
            'hoofdvestiging': {
                'vestigingsnummer': '000039794172',
                'kvkNummer': '71620850',
                'formeleRegistratiedatum': '20180511',
                'materieleRegistratie': {'datumAanvang': '20180509'},
                'eersteHandelsnaam': 'ASQ Global B.V.',
                'indHoofdvestiging': 'Ja',
                'indCommercieleVestiging': 'Ja',
                'totaalWerkzamePersonen': 0,
                'adressen': [
                    {
                        'type': 'bezoekadres',
                        'indAfgeschermd': 'Nee',
                        'volledigAdres': 'Nieuwe Keizersgracht 1 A 1018DR Amsterdam',
                        'straatnaam': 'Nieuwe Keizersgracht',
                        'huisnummer': 1,
                        'huisletter': 'A',
                        'postcode': '1018DR',
                        'plaats': 'Amsterdam',
                        'land': 'Nederland',
                    }
                ],
                'links': [
                    {
                        'rel': 'self',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/71620850/hoofdvestiging',
                    },
                    {
                        'rel': 'vestigingen',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/71620850/vestigingen',
                    },
                    {
                        'rel': 'basisprofiel',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/71620850',
                    },
                    {
                        'rel': 'vestigingsprofiel',
                        'href': 'https://api.kvk.nl/api/v1/vestigingsprofielen/000039794172',
                    },
                ],
            },
            'eigenaar': {
                'rsin': '858786692',
                'rechtsvorm': 'Besloten Vennootschap',
                'uitgebreideRechtsvorm': 'Besloten Vennootschap',
                'links': [
                    {
                        'rel': 'self',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/71620850/eigenaar',
                    },
                    {
                        'rel': 'basisprofiel',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/71620850',
                    },
                ],
                'adressen': [
                    {
                        'type': 'bezoekadres',
                        'indAfgeschermd': 'Nee',
                        'volledigAdres': 'Nieuwe Keizersgracht 1 A 1018DR Amsterdam',
                        'straatnaam': 'Nieuwe Keizersgracht',
                        'huisnummer': 1,
                        'huisletter': 'A',
                        'postcode': '1018DR',
                        'plaats': 'Amsterdam',
                        'land': 'Nederland',
                    }
                ],
            },
        },
    },
    '58462562': {
        'kvkNummer': '58462562',
        'indNonMailing': 'Nee',
        'naam': 'Stichting WOW Amsterdam',
        'formeleRegistratiedatum': '20180511',
        'materieleRegistratie': {'datumAanvang': '20180509'},
        'totaalWerkzamePersonen': 0,
        'statutaireNaam': 'Stichting WOW Amsterdam',
        'handelsnamen': [{'naam': 'Stichting WOW Amsterdam', 'volgorde': 0}],
        'sbiActiviteiten': [
            {
                'sbiCode': '6312',
                'sbiOmschrijving': 'Webportals',
                'indHoofdactiviteit': 'Ja',
            },
            {
                'sbiCode': '70102',
                'sbiOmschrijving': 'Holdings (geen financiële)',
                'indHoofdactiviteit': 'Nee',
            },
        ],
        'links': [
            {
                'rel': 'self',
                'href': 'https://api.kvk.nl/api/v1/basisprofielen/58462562',
            },
            {
                'rel': 'vestigingen',
                'href': 'https://api.kvk.nl/api/v1/basisprofielen/58462562/vestigingen',
            },
        ],
        '_embedded': {
            'hoofdvestiging': {
                'vestigingsnummer': '000039794171',
                'kvkNummer': '58462562',
                'formeleRegistratiedatum': '20180511',
                'materieleRegistratie': {'datumAanvang': '20180509'},
                'eersteHandelsnaam': 'Stichting WOW Amsterdam',
                'indHoofdvestiging': 'Ja',
                'indCommercieleVestiging': 'Ja',
                'totaalWerkzamePersonen': 0,
                'adressen': [
                    {
                        'type': 'bezoekadres',
                        'indAfgeschermd': 'Nee',
                        'volledigAdres': 'Wiltzanghlaan 60, 1061 HC Amsterdam',
                        'straatnaam': 'Wiltzanghlaan',
                        'huisnummer': 60,
                        'huisletter': '',
                        'postcode': '1061HC',
                        'plaats': 'Amsterdam',
                        'land': 'Nederland',
                    }
                ],
                'links': [
                    {
                        'rel': 'self',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/58462562/hoofdvestiging',
                    },
                    {
                        'rel': 'vestigingen',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/58462562/vestigingen',
                    },
                    {
                        'rel': 'basisprofiel',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/58462562',
                    },
                    {
                        'rel': 'vestigingsprofiel',
                        'href': 'https://api.kvk.nl/api/v1/vestigingsprofielen/000039794171',
                    },
                ],
            },
            'eigenaar': {
                'rsin': '858786692',
                'rechtsvorm': 'Besloten Vennootschap',
                'uitgebreideRechtsvorm': 'Besloten Vennootschap',
                'links': [
                    {
                        'rel': 'self',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/58462562/eigenaar',
                    },
                    {
                        'rel': 'basisprofiel',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/58462562',
                    },
                ],
                'adressen': [
                    {
                        'type': 'bezoekadres',
                        'indAfgeschermd': 'Nee',
                        'volledigAdres': 'Wiltzanghlaan 60, 1061 HC Amsterdam',
                        'straatnaam': 'Wiltzanghlaan',
                        'huisnummer': 60,
                        'huisletter': '',
                        'postcode': '1061HC',
                        'plaats': 'Amsterdam',
                        'land': 'Nederland',
                    }
                ],
            },
        },
    },
    '57851328': {
        'kvkNummer': '57851328',
        'indNonMailing': 'Nee',
        'naam': 'Fair Focus Communicatie',
        'formeleRegistratiedatum': '20180511',
        'materieleRegistratie': {'datumAanvang': '20180509'},
        'totaalWerkzamePersonen': 0,
        'statutaireNaam': 'Fair Focus Communicatie',
        'handelsnamen': [{'naam': 'Fair Focus Communicatie', 'volgorde': 0}],
        'sbiActiviteiten': [
            {
                'sbiCode': '6312',
                'sbiOmschrijving': 'Webportals',
                'indHoofdactiviteit': 'Ja',
            },
            {
                'sbiCode': '70102',
                'sbiOmschrijving': 'Holdings (geen financiële)',
                'indHoofdactiviteit': 'Nee',
            },
        ],
        'links': [
            {
                'rel': 'self',
                'href': 'https://api.kvk.nl/api/v1/basisprofielen/57851328',
            },
            {
                'rel': 'vestigingen',
                'href': 'https://api.kvk.nl/api/v1/basisprofielen/57851328/vestigingen',
            },
        ],
        '_embedded': {
            'hoofdvestiging': {
                'vestigingsnummer': '000039794171',
                'kvkNummer': '57851328',
                'formeleRegistratiedatum': '20180511',
                'materieleRegistratie': {'datumAanvang': '20180509'},
                'eersteHandelsnaam': 'Fair Focus Communicatie',
                'indHoofdvestiging': 'Ja',
                'indCommercieleVestiging': 'Ja',
                'totaalWerkzamePersonen': 0,
                'adressen': [
                    {
                        'type': 'bezoekadres',
                        'indAfgeschermd': 'Nee',
                        'volledigAdres': 'Den Texstraat 21h, 1017 XX Amsterdam',
                        'straatnaam': 'Den Texstraat',
                        'huisnummer': 21,
                        'huisletter': 'h',
                        'postcode': '1017XX',
                        'plaats': 'Amsterdam',
                        'land': 'Nederland',
                    }
                ],
                'links': [
                    {
                        'rel': 'self',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/57851328/hoofdvestiging',
                    },
                    {
                        'rel': 'vestigingen',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/57851328/vestigingen',
                    },
                    {
                        'rel': 'basisprofiel',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/57851328',
                    },
                    {
                        'rel': 'vestigingsprofiel',
                        'href': 'https://api.kvk.nl/api/v1/vestigingsprofielen/000039794170',
                    },
                ],
            },
            'eigenaar': {
                'rsin': '858786692',
                'rechtsvorm': 'Besloten Vennootschap',
                'uitgebreideRechtsvorm': 'Besloten Vennootschap',
                'links': [
                    {
                        'rel': 'self',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/57851328/eigenaar',
                    },
                    {
                        'rel': 'basisprofiel',
                        'href': 'https://api.kvk.nl/api/v1/basisprofielen/57851328',
                    },
                ],
                'adressen': [
                    {
                        'type': 'bezoekadres',
                        'indAfgeschermd': 'Nee',
                        'volledigAdres': 'Den Texstraat 21h, 1017 XX Amsterdam',
                        'straatnaam': 'Den Texstraat',
                        'huisnummer': 21,
                        'huisletter': 'h',
                        'postcode': '1017XX',
                        'plaats': 'Amsterdam',
                        'land': 'Nederland',
                    }
                ],
            },
        },
    },
}


MOCKED_KVK_SEARCH = {
    'pagina': 1,
    'resultatenPerPagina': 10,
    'totaal': 3,
    'resultaten': [
        {
            'kvkNummer': '71620850',
            'vestigingsnummer': '000039794172',
            'naam': 'ASQ Global B.V.',
            'adres': {
                'binnenlandsAdres': {
                    'type': 'bezoekadres',
                    'straatnaam': 'Nieuwe Keizersgracht',
                    'plaats': 'Amsterdam',
                }
            },
            'type': 'hoofdvestiging',
            'links': [
                {
                    'rel': 'basisprofiel',
                    'href': 'https://api.kvk.nl/api/v1/basisprofielen/71620850',
                },
                {
                    'rel': 'vestigingsprofiel',
                    'href': 'https://api.kvk.nl/api/v1/vestigingsprofielen/000039794172',
                },
            ],
        },
        {
            'kvkNummer': '58462562',
            'vestigingsnummer': '000039794171',
            'naam': 'Stichting WOW Amsterdam',
            'adres': {
                'binnenlandsAdres': {
                    'type': 'bezoekadres',
                    'straatnaam': 'Wiltzanghlaan',
                    'plaats': 'Amsterdam',
                }
            },
            'type': 'hoofdvestiging',
            'links': [
                {
                    'rel': 'basisprofiel',
                    'href': 'https://api.kvk.nl/api/v1/basisprofielen/58462562',
                },
                {
                    'rel': 'vestigingsprofiel',
                    'href': 'https://api.kvk.nl/api/v1/vestigingsprofielen/000039794171',
                },
            ],
        },
        {
            'kvkNummer': '57851328',
            'vestigingsnummer': '000039794170',
            'naam': 'Fair Focus Communicatie',
            'adres': {
                'binnenlandsAdres': {
                    'type': 'bezoekadres',
                    'straatnaam': 'Den Texstraat',
                    'plaats': 'Amsterdam',
                }
            },
            'type': 'hoofdvestiging',
            'links': [
                {
                    'rel': 'basisprofiel',
                    'href': 'https://api.kvk.nl/api/v1/basisprofielen/57851328',
                },
                {
                    'rel': 'vestigingsprofiel',
                    'href': 'https://api.kvk.nl/api/v1/vestigingsprofielen/000039794170',
                },
            ],
        },
    ],
    'links': [
        {
            'rel': 'self',
            'href': 'https://api.kvk.nl/api/v2/zoeken?kvknummer=71620850&pagina=1&resultatenperpagina=10',
        }
    ],
}


MOCKED_UPLOAD_IMAGE_RESPONSE = {
    'error': None,
    'response': {
        'fileId': '617fd2318149c6515202ff69',
        'name': 'img_c242c993-721e-4799-983d-acc57d3032e0_5IZlwkZ8LC.jpg',
        'size': 4921,
        'filePath': 'https://media.asq.global/examples/space/6_vUDj8Nsdb.jpg',
        'url': 'https://media.asq.global/examples/space/6_vUDj8Nsdb.jpg',
        'fileType': 'image',
        'height': 168,
        'width': 299,
        'thumbnailUrl': 'https://media.asq.global/examples/space/6_vUDj8Nsdb.jpg',
        'AITags': None,
    },
}

MOCKED_ZAPIER_RESPONSE = {
    'id': "ec22d92d-ab33-4a5c-9ca3-7fef29b93cb9",
    'request_id': "6274f9b9-b1bf-4c67-86f1-755b3631e670",
    'attempt': "6274f9b9-b1bf-4c67-86f1-755b3631e670",
    'status': "success",
}

STORYBLOK_LINKS_API_RESPONSE = {
    "links": {
        "e73010c2-767d-404b-b29d-3294c8a22524": {
            "id": 511988657,
            "uuid": "e73010c2-767d-404b-b29d-3294c8a22524",
            "slug": "helpdesk/algemeen",
            "path": None,
            "parent_id": 511988468,
            "name": "Algemeen",
            "is_folder": True,
            "published": False,
            "is_startpage": False,
            "position": -40,
            "real_path": "/helpdesk/general",
            "alternates": [
                {
                    "path": "helpdesk/general",
                    "name": "General",
                    "lang": "en",
                    "published": False,
                    "translated_slug": "helpdesk/general",
                }
            ],
        },
        "b4143922-c25d-4e36-a36a-7e095064045b": {
            "id": 511988627,
            "uuid": "b4143922-c25d-4e36-a36a-7e095064045b",
            "slug": "helpdesk/verhuurders",
            "path": None,
            "parent_id": 511988468,
            "name": "Verhuurders",
            "is_folder": True,
            "published": False,
            "is_startpage": False,
            "position": -30,
            "real_path": "/helpdesk/landlords",
            "alternates": [
                {
                    "path": "helpdesk/landlords",
                    "name": "Landlords",
                    "lang": "en",
                    "published": False,
                    "translated_slug": "helpdesk/landlords",
                }
            ],
        },
        "adef7051-4fe9-4d34-8b70-1f86c7ba9437": {
            "id": 511988625,
            "uuid": "adef7051-4fe9-4d34-8b70-1f86c7ba9437",
            "slug": "helpdesk/huurders",
            "path": None,
            "parent_id": 511988468,
            "name": "Huurders",
            "is_folder": True,
            "published": False,
            "is_startpage": False,
            "position": -20,
            "real_path": "/helpdesk/tenants",
            "alternates": [
                {
                    "path": "helpdesk/tenants",
                    "name": "Tenants",
                    "lang": "en",
                    "published": False,
                    "translated_slug": "helpdesk/tenants",
                }
            ],
        },
        "d60fc37a-9e24-4e13-8a70-b384e726904f": {
            "id": 511988600,
            "uuid": "d60fc37a-9e24-4e13-8a70-b384e726904f",
            "slug": "helpdesk/over-we-meet",
            "path": None,
            "parent_id": 511988468,
            "name": "Over ASQ Global",
            "is_folder": True,
            "published": False,
            "is_startpage": False,
            "position": -10,
            "real_path": "/helpdesk/over-we-meet",
            "alternates": [
                {
                    "path": "helpdesk/about-we-meet",
                    "name": "About ASQ Global",
                    "lang": "en",
                    "published": False,
                    "translated_slug": "helpdesk/about-we-meet",
                }
            ],
        },
        "7769e4d0-f37b-4684-a560-5371c25044ce": {
            "id": 511988493,
            "uuid": "7769e4d0-f37b-4684-a560-5371c25044ce",
            "slug": "helpdesk/algemene-voorwarden",
            "path": None,
            "parent_id": 511988468,
            "name": "Algemene Voorwarden",
            "is_folder": True,
            "published": False,
            "is_startpage": False,
            "position": 0,
            "real_path": "/helpdesk/general-conditions",
            "alternates": [
                {
                    "path": "helpdesk/general-conditions",
                    "name": "General Conditions",
                    "lang": "en",
                    "published": False,
                    "translated_slug": "helpdesk/general-conditions",
                }
            ],
        },
    }
}

STORYBLOK_HOW_TO_ARTICLES_RESPONSE = {
    "stories": [
        {
            "name": "Hoe organiseer je een succesvolle vergadering?",
            "created_at": "2024-07-01T07:36:56.710Z",
            "published_at": "2024-07-01T07:40:29.393Z",
            "id": 517338285,
            "uuid": "32e728df-2a33-4fec-a1b5-a78c94faa55e",
            "content": {
                "_uid": "97000922-c5c1-409f-880e-af0dd89a8c7c",
                "block": [
                    {
                        "tag": "",
                        "_uid": "11da21a2-b77b-4ff3-9eac-7a7652e8348a",
                        "class": "",
                        "style": "",
                        "headline": "Hoe organiseer je een succesvolle vergadering?",
                        "component": "Headline",
                    },
                    {
                        "_uid": "e5b54c72-382c-4eab-ac00-d74ede4ae589",
                        "component": "markBlock",
                        "markBlock": {
                            "_uid": "17ef1e95-9485-4ad9-b05b-d7e98ea57a77",
                            "html": (
                                "<p>Hebben jouw vergaderingen vaak geen structuur, duren ze te lang, of ben je voor het"
                                " eerst verantwoordelijk voor het organiseren van een vergadering? Een goede "
                                "voorbereiding is essentieel om vergaderingen efficiënt en effectief te laten verlopen."
                                " Hier lees je hoe je een vergadering organiseert en waarom dat belangrijk is.</p>\n"
                            ),
                            "plugin": "markdown-html",
                            "original": (
                                "Hebben jouw vergaderingen vaak geen structuur, duren ze te lang, of ben je voor het "
                                "eerst verantwoordelijk voor het organiseren van een vergadering? Een goede "
                                "voorbereiding is essentieel om vergaderingen efficiënt en effectief te laten verlopen."
                                " Hier lees je hoe je een vergadering organiseert en waarom dat belangrijk is."
                            ),
                        },
                    },
                    {
                        "_uid": "6bc3c37b-afbf-4462-ad58-8ce4d74261ea",
                        "columns": [
                            {
                                "_uid": "0e318ec8-8941-43eb-a67c-ddae9898bf96",
                                "body": [
                                    {
                                        "_uid": "df2078d5-5917-4be2-9ed1-c27609f3eacc",
                                        "component": "markBlock",
                                        "markBlock": {
                                            "_uid": "311a515c-5bf9-45b0-8ba6-b2d797527ad5",
                                            "html": (
                                                "<h2 id=\"wat-is-onderhandelen-\">Wat is Onderhandelen?</h2>\n<h3 id="
                                                "\"wat-is-onderhandelen-\">Wat is onderhandelen?</h3>\n<p>Onderhandelen"
                                                " is het proces waarbij twee of meer partijen tot een overeenkomst "
                                                "proberen te komen door middel van communicatie en compromis. Het doel"
                                                " is om een wederzijds voordelige oplossing te vinden.</p>\n<h3 id=\""
                                                "wat-is-negotiatie-\">Wat is Negotiatie?</h3>\n<p>Negotiatie is een "
                                                "ander woord voor onderhandelen en verwijst naar hetzelfde proces van "
                                                "het bereiken van overeenstemming door middel van discussie en "
                                                "onderhandeling.</p>\n<h2 id=\"voorbereiding-op-onderhandelingen\">"
                                                "Voorbereiding op Onderhandelingen</h2>\n<h3 id=\"het-belang-van-een-"
                                                "goede-voorbereiding\">Het Belang van een goede Voorbereiding</h3>\n<p>"
                                                "Een goede voorbereiding is essentieel voor een succesvolle "
                                                "onderhandeling. Door je doelen en verwachtingen van tevoren duidelijk "
                                                "te stellen, kun je effectiever communiceren en betere resultaten "
                                                "behalen.</p>\n<h3 id=\"stel-doelen-en-verwachtingen-op\">Stel Doelen "
                                                "en Verwachtingen op</h3>\n<p>Stel duidelijke, meetbare doelen voor "
                                                "wat je wilt bereiken. Weet wat je minimum en maximum is, en wees "
                                                "voorbereid op mogelijke tegenvoorstellen.</p>\n"
                                            ),
                                            "plugin": "markdown-html",
                                            "original": (
                                                "## Wat is Onderhandelen?\n\n### Wat is onderhandelen?\nOnderhandelen "
                                                "is het proces waarbij twee of meer partijen tot een overeenkomst "
                                                "proberen te komen door middel van communicatie en compromis. Het doel "
                                                "is om een wederzijds voordelige oplossing te vinden.\n\n### Wat is "
                                                "Negotiatie?\nNegotiatie is een ander woord voor onderhandelen en "
                                                "verwijst naar hetzelfde proces van het bereiken van overeenstemming "
                                                "door middel van discussie en onderhandeling.\n\n## Voorbereiding op "
                                                "Onderhandelingen\n\n### Het Belang van een goede Voorbereiding\nEen "
                                                "goede voorbereiding is essentieel voor een succesvolle onderhandeling."
                                                " Door je doelen en verwachtingen van tevoren duidelijk te stellen, kun"
                                                " je effectiever communiceren en betere resultaten behalen.\n\n### Stel"
                                                " Doelen en Verwachtingen op\nStel duidelijke, meetbare doelen voor wat"
                                                " je wilt bereiken. Weet wat je minimum en maximum is, en wees "
                                                "voorbereid op mogelijke tegenvoorstellen.\n\n"
                                            ),
                                        },
                                    }
                                ],
                                "class": "",
                                "style": "",
                                "component": "column",
                            },
                            {
                                "_uid": "bfd5c819-30de-4e0b-829f-0f39bbf82d9e",
                                "elements": [
                                    {
                                        "_uid": "df556a99-b9cb-463a-9872-6c2f72f526eb",
                                        "width": "450",
                                        "height": "750",
                                        "imageAlt": "",
                                        "language": "",
                                        "component": "HeroImage",
                                        "heroImage": {
                                            "id": 16413058,
                                            "alt": "",
                                            "name": "",
                                            "focus": "",
                                            "title": "",
                                            "source": "",
                                            "filename": (
                                                "https://a.storyblok.com/f/114930/1080x1920/8797ead56d/blog-vergaderin"
                                                "gen-asq-global.png"
                                            ),
                                            "copyright": "",
                                            "fieldtype": "asset",
                                            "meta_data": {},
                                            "is_private": False,
                                            "is_external_url": False,
                                        },
                                        "imageTitle": "",
                                    }
                                ],
                                "component": "one_column",
                            },
                        ],
                        "component": "grid",
                    },
                    {
                        "_uid": "a7f4d552-fa00-426f-9be1-0e38ed33e480",
                        "columns": [
                            {
                                "_uid": "7bf508d1-25ab-4c96-9055-3898f3250b8d",
                                "elements": [
                                    {
                                        "_uid": "42c8d3b5-4fc5-437d-8a86-8695809f9c28",
                                        "width": "450",
                                        "height": "750",
                                        "imageAlt": "",
                                        "language": "",
                                        "component": "HeroImage",
                                        "heroImage": {
                                            "id": 16413110,
                                            "alt": "",
                                            "name": "",
                                            "focus": "",
                                            "title": "",
                                            "source": "",
                                            "filename": (
                                                "https://a.storyblok.com/f/114930/1080x1920/e1641586d2/foto-blog-meerde"
                                                "re-locaties.png"
                                            ),
                                            "copyright": "",
                                            "fieldtype": "asset",
                                            "meta_data": {},
                                            "is_private": False,
                                            "is_external_url": False,
                                        },
                                        "imageTitle": "",
                                    }
                                ],
                                "component": "one_column",
                            },
                            {
                                "_uid": "8eeb8e49-28a0-45eb-9761-324598df21f1",
                                "body": [
                                    {
                                        "_uid": "0dbafc7a-93e9-4fba-8741-e65681b5dcbd",
                                        "component": "markBlock",
                                        "markBlock": {
                                            "_uid": "836c334f-8b63-4276-bf8f-1ae4a18b707a",
                                            "html": (
                                                "<h2 id=\"onderhandelingsstrategie-n\">Onderhandelingsstrategieën</h2>"
                                                "\n<h3 id=\"verschillende-onderhandelingsstijlen\">Verschillende "
                                                "Onderhandelingsstijlen</h3>\n<p>Er zijn verschillende stijlen van "
                                                "onderhandelen, zoals competitief, collaboratief, en compromisgericht. "
                                                "Het is belangrijk om de juiste stijl te kiezen op basis van de "
                                                "situatie en de tegenpartij.</p>\n<h3 id=\"het-kiezen-van-de-juiste-"
                                                "onderhandelingsstrategie\">Het Kiezen van de Juiste "
                                                "Onderhandelingsstrategie</h3>\n<p>Bepaal je strategie op basis van je "
                                                "doelen en de dynamiek van de onderhandeling. Soms is het beter om "
                                                "&#39;hard to get&#39; te spelen, terwijl een andere keer een meer "
                                                "collaboratieve aanpak effectiever kan zijn.</p>\n<h2 id=\"de-kunst-"
                                                "van-het-vragen-stellen\">De Kunst van het Vragen Stellen</h2>\n<h3 "
                                                "id=\"hoe-wijs-je-iemand-netjes-af\">Hoe Wijs je Iemand Netjes Af</h3>"
                                                "\n<p>Het kan moeilijk zijn om iemand af te wijzen zonder de relatie te"
                                                " schaden. Gebruik beleefde, maar duidelijke taal om je punt over te "
                                                "brengen.</p>\n<h3 id=\"voorbeeldzinnen-voor-het-onderhandelen-ver-je"
                                                "-salaris\">Voorbeeldzinnen voor het Onderhandelen ver je Salaris</h3>"
                                                "\n<p>&quot;Ik waardeer het aanbod, maar op basis van mijn ervaring en "
                                                "marktwaarde had ik iets anders in gedachten.&quot;</p>\n<p>&quot;Zou "
                                                "er ruimte zijn voor onderhandeling wat betreft het salaris?&quot;</p>"
                                                "\n"
                                            ),
                                            "plugin": "markdown-html",
                                            "original": (
                                                "## Onderhandelingsstrategieën\n### Verschillende "
                                                "Onderhandelingsstijlen\nEr zijn verschillende stijlen van "
                                                "onderhandelen, zoals competitief, collaboratief, en compromisgericht. "
                                                "Het is belangrijk om de juiste stijl te kiezen op basis van de "
                                                "situatie en de tegenpartij.\n### Het Kiezen van de Juiste "
                                                "Onderhandelingsstrategie\nBepaal je strategie op basis van je doelen "
                                                "en de dynamiek van de onderhandeling. Soms is het beter om 'hard to "
                                                "get' te spelen, terwijl een andere keer een meer collaboratieve aanpak"
                                                " effectiever kan zijn.\n\n## De Kunst van het Vragen Stellen\n### Hoe "
                                                "Wijs je Iemand Netjes Af\nHet kan moeilijk zijn om iemand af te wijzen"
                                                " zonder de relatie te schaden. Gebruik beleefde, maar duidelijke taal"
                                                " om je punt over te brengen.\n\n### Voorbeeldzinnen voor het "
                                                "Onderhandelen ver je Salaris\n\"Ik waardeer het aanbod, maar op basis "
                                                "van mijn ervaring en marktwaarde had ik iets anders in gedachten."
                                                "\"\n\n\"Zou er ruimte zijn voor onderhandeling wat betreft het salaris"
                                                "?\"\n\n"
                                            ),
                                        },
                                    }
                                ],
                                "class": "",
                                "style": "",
                                "component": "column",
                            },
                        ],
                        "component": "grid",
                    },
                    {
                        "_uid": "7d9a0291-6446-4bee-ab3d-7412cc56ef27",
                        "columns": [
                            {
                                "_uid": "314e69c8-a859-404b-a768-3318e62ae5fb",
                                "body": [
                                    {
                                        "_uid": "826c4e52-438c-404e-837b-85806272cbe2",
                                        "component": "markBlock",
                                        "markBlock": {
                                            "_uid": "74b1a38f-c83f-43e4-aa9f-01e705d6b397",
                                            "html": (
                                                "<h2 id=\"actieve-luistervaardigheden\">Actieve Luistervaardigheden"
                                                "</h2>\n<h3 id=\"waarom-is-goed-luisteren-cruciaal-\">Waarom is goed "
                                                "luisteren cruciaal?</h3>\n<p>Luisteren is een van de belangrijkste "
                                                "vaardigheden in onderhandelen. Door goed te luisteren, kun je beter"
                                                " begrijpen wat de andere partij wil en hierop inspelen.</p>\n<h3 id="
                                                "\"goede-technieken-voor-actief-luisteren\">Goede Technieken voor"
                                                " Actief Luisteren</h3>\n<p>Maak oogcontact en knik instemmend.\n"
                                                "Herhaal en vat samen wat de ander zegt om duidelijkheid te krijgen."
                                                " Zo zorg je ook dat je zeker weet dat je de andere goed begrijpt. "
                                                "</p>\n<h2 id=\"lichaamstaal-en-non-verbale-communicatie\">Lichaamstaal"
                                                " en Non-verbale Communicatie</h2>\n<h3 id=\"de-kracht-van-"
                                                "lichaamstaal\">De Kracht van Lichaamstaal</h3>\n<p>Lichaamstaal "
                                                "kan meer zeggen dan woorden. Let op je eigen houding, gebaren en "
                                                "gezichtsuitdrukkingen om je boodschap te versterken. Maar let ook "
                                                "op de lichaamstaal van de ander, hier kun je ook veel uit opmaken."
                                                "</p>\n<h3 id=\"signalen-om-op-te-letten\">Signalen om op te Letten<"
                                                "/h3>\n<p>Let op tekenen van ongemak of interesse bij de andere partij,"
                                                " zoals gekruiste armen of een glimlach. Deze signalen kunnen je "
                                                "helpen om je strategie aan te passen.</p>\n"
                                            ),
                                            "plugin": "markdown-html",
                                            "original": (
                                                "## Actieve Luistervaardigheden\n### Waarom is goed luisteren cruciaa"
                                                "l?\nLuisteren is een van de belangrijkste vaardigheden in onderhandel"
                                                "en. Door goed te luisteren, kun je beter begrijpen wat de andere part"
                                                "ij wil en hierop inspelen.\n### Goede Technieken voor Actief Luistere"
                                                "n\nMaak oogcontact en knik instemmend.\nHerhaal en vat samen wat de a"
                                                "nder zegt om duidelijkheid te krijgen. Zo zorg je ook dat je zeker we"
                                                "et dat je de andere goed begrijpt. \n## Lichaamstaal en Non-verbale C"
                                                "ommunicatie\n### De Kracht van Lichaamstaal\nLichaamstaal kan meer z"
                                                "eggen dan woorden. Let op je eigen houding, gebaren en gezichtsuitdr"
                                                "ukkingen om je boodschap te versterken. Maar let ook op de lichaamst"
                                                "aal van de ander, hier kun je ook veel uit opmaken.\n### Signalen om"
                                                " op te Letten\nLet op tekenen van ongemak of interesse bij de andere"
                                                " partij, zoals gekruiste armen of een glimlach. Deze signalen kunnen"
                                                " je helpen om je strategie aan te passen.\n"
                                            ),
                                        },
                                    }
                                ],
                                "class": "",
                                "style": "",
                                "component": "column",
                            },
                            {
                                "_uid": "d9d1c5ef-d94b-4c8b-8516-7777e542113f",
                                "elements": [
                                    {
                                        "_uid": "bf401be0-a62e-4825-bed8-2c405eb13456",
                                        "width": "450",
                                        "height": "750",
                                        "imageAlt": "",
                                        "language": "",
                                        "component": "HeroImage",
                                        "heroImage": {
                                            "id": 16413223,
                                            "alt": "",
                                            "name": "",
                                            "focus": "",
                                            "title": "",
                                            "source": "",
                                            "filename": (
                                                "https://a.storyblok.com/f/114930/1080x1920/b3fba45b6f/vergaderruimte-i"
                                                "ndeling-blog.png"
                                            ),
                                            "copyright": "",
                                            "fieldtype": "asset",
                                            "meta_data": {},
                                            "is_private": False,
                                            "is_external_url": False,
                                        },
                                        "imageTitle": "",
                                    }
                                ],
                                "component": "one_column",
                            },
                        ],
                        "component": "grid",
                    },
                    {
                        "_uid": "efa18ab4-b0d5-4849-bf63-9fb32bb70926",
                        "columns": [
                            {
                                "_uid": "2732d9fb-833e-4efa-8312-ce7d93b3a595",
                                "elements": [
                                    {
                                        "_uid": "25f08c40-0bbd-4c62-817a-4fdc627d2dfa",
                                        "width": "450",
                                        "height": "750",
                                        "imageAlt": "",
                                        "language": "",
                                        "component": "HeroImage",
                                        "heroImage": {
                                            "id": 16413254,
                                            "alt": "",
                                            "name": "",
                                            "focus": "",
                                            "title": "",
                                            "source": "",
                                            "filename": (
                                                "https://a.storyblok.com/f/114930/1080x1920/4af1a700d2/vergaderruimte"
                                                "-gids-blog.png"
                                            ),
                                            "copyright": "",
                                            "fieldtype": "asset",
                                            "meta_data": {},
                                            "is_private": False,
                                            "is_external_url": False,
                                        },
                                        "imageTitle": "",
                                    }
                                ],
                                "component": "one_column",
                            },
                            {
                                "_uid": "e06a5b57-bdea-4d0e-a25d-0e130070f71a",
                                "body": [
                                    {
                                        "_uid": "35f3aeb0-fa19-45d4-a333-8d601862083b",
                                        "component": "markBlock",
                                        "markBlock": {
                                            "_uid": "0fd21767-409e-444b-accc-9938a09b4711",
                                            "html": (
                                                "<h2 id=\"effectief-argumenteren\">Effectief Argumenteren</h2>\n<h3 i"
                                                "d=\"argumenten-opbouwen\">Argumenten Opbouwen</h3>\n<p>Gebruik logisc"
                                                "he, goed onderbouwde argumenten om je standpunt te verdedigen. Waarom"
                                                " is jouw standpunt het beste? Bereid je voor met feiten en cijfers.</"
                                                "p>\n<h3 id=\"overtuigingstechnieken\">Overtuigingstechnieken</h3>\n<p"
                                                ">Maak gebruik van technieken zoals storytelling en het benadrukken va"
                                                "n wederzijds voordeel om de andere partij te overtuigen.</p>\n<h2 id="
                                                "\"concessies-doen\">Concessies Doen</h2>\n<h3 id=\"wat-houdt-het-in-o"
                                                "m-concessies-te-doen-\">Wat houdt het in om concessies te doen?</h3>"
                                                "\n<p>Concessies doen betekent dat je iets opgeeft om iets anders te "
                                                "krijgen. Zo laat je een ander zien dat je bereid bent om een deel va"
                                                "n jouw standpunt op te geven om tot een overeenkomst te komen. Het i"
                                                "s een belangrijk onderdeel van onderhandelen en helpt om tot een ove"
                                                "reenkomst te komen.</p>\n<h3 id=\"het-belang-van-geven-en-nemen-in-o"
                                                "nderhandelingen\">Het Belang van Geven en Nemen in Onderhandelingen<"
                                                "/h3>\n<p>Wees bereid om compromissen te sluiten en laat zien dat je "
                                                "flexibel bent. Dit kan de ander stimuleren om ook concessies te doen"
                                                ", zo kom je gemakkelijker tot een overeenkomst. </p>\n"
                                            ),
                                            "plugin": "markdown-html",
                                            "original": (
                                                "## Effectief Argumenteren\n### Argumenten Opbouwen\nGebruik logische"
                                                ", goed onderbouwde argumenten om je standpunt te verdedigen. Waarom i"
                                                "s jouw standpunt het beste? Bereid je voor met feiten en cijfers.\n##"
                                                "# Overtuigingstechnieken\nMaak gebruik van technieken zoals storytell"
                                                "ing en het benadrukken van wederzijds voordeel om de andere partij te"
                                                " overtuigen.\n\n## Concessies Doen\n### Wat houdt het in om concessi"
                                                "es te doen?\nConcessies doen betekent dat je iets opgeeft om iets an"
                                                "ders te krijgen. Zo laat je een ander zien dat je bereid bent om een"
                                                " deel van jouw standpunt op te geven om tot een overeenkomst te kome"
                                                "n. Het is een belangrijk onderdeel van onderhandelen en helpt om tot"
                                                " een overeenkomst te komen.\n### Het Belang van Geven en Nemen in On"
                                                "derhandelingen\nWees bereid om compromissen te sluiten en laat zien "
                                                "dat je flexibel bent. Dit kan de ander stimuleren om ook concessies "
                                                "te doen, zo kom je gemakkelijker tot een overeenkomst. \n\n"
                                            ),
                                        },
                                    }
                                ],
                                "class": "",
                                "style": "",
                                "component": "column",
                            },
                        ],
                        "component": "grid",
                    },
                    {
                        "_uid": "f95d4a84-6396-4ca2-bc88-0971f047b62c",
                        "columns": [
                            {
                                "_uid": "ce47d09d-481c-4d3d-bbdd-5c4356bf74ce",
                                "body": [
                                    {
                                        "_uid": "5c17ec51-8867-477d-a32d-c16e976b05f3",
                                        "component": "markBlock",
                                        "markBlock": {
                                            "_uid": "1cc33fa4-9b74-4feb-98ef-c0f423a1c08b",
                                            "html": (
                                                "<h2 id=\"onderhandelen-over-prijzen-en-offertes\">Onderhandelen Over"
                                                " Prijzen en Offertes</h2>\n<h3 id=\"technieken-om-de-beste-prijs-te-"
                                                "krijgen\">Technieken om de Beste Prijs te Krijgen</h3>\n<p>Begin met"
                                                " een lager bod en werk naar boven.\nOnderzoek marktprijzen om een re"
                                                "alistischer beeld te krijgen van wat je kunt vragen.</p>\n<h3 id=\"c"
                                                "ontract-onderhandeling\">Contract Onderhandeling</h3>\n<p>Lees altij"
                                                "d de kleine lettertjes en zorg ervoor dat alle afspraken duidelijk z"
                                                "ijn vastgelegd voordat je een contract ondertekent. Let ook op goed "
                                                "op dat alles helder in het contract wordt vernoemd, zo voorkom je d"
                                                "at je voor verrassingen komt te staan. </p>\n<h2 id=\"omgaan-met-moe"
                                                "ilijke-onderhandelingen\">Omgaan met Moeilijke Onderhandelingen</h2>"
                                                "\n<h3 id=\"langdurig-onderhandelen\">Langdurig Onderhandelen</h3>\n"
                                                "<p>Soms kunnen onderhandelingen lang duren. Blijf geduldig en houd "
                                                "je doelen in zicht. Geef niet zomaar, soms kan het doel van de tege"
                                                "nstander zijn om ervoor te zorgen dat je opgeeft. </p>\n<h3 id=\"om"
                                                "gaan-met-moeilijke-tegenstanders\">Omgaan met Moeilijke Tegenstande"
                                                "rs</h3>\n<p>Blijf kalm en professioneel, zelfs als de ander moeilij"
                                                "k doet. Probeer hun standpunt te begrijpen en zoek naar gemeenschap"
                                                "pelijke grond.</p>\n"
                                            ),
                                            "plugin": "markdown-html",
                                            "original": (
                                                "## Onderhandelen Over Prijzen en Offertes\n### Technieken om de Bes"
                                                "te Prijs te Krijgen\nBegin met een lager bod en werk naar boven.\nO"
                                                "nderzoek marktprijzen om een realistischer beeld te krijgen van wat"
                                                " je kunt vragen.\n### Contract Onderhandeling\nLees altijd de klein"
                                                "e lettertjes en zorg ervoor dat alle afspraken duidelijk zijn vastge"
                                                "legd voordat je een contract ondertekent. Let ook op goed op dat all"
                                                "es helder in het contract wordt vernoemd, zo voorkom je dat je voor "
                                                "verrassingen komt te staan. \n\n## Omgaan met Moeilijke Onderhandeli"
                                                "ngen\n### Langdurig Onderhandelen\nSoms kunnen onderhandelingen lang"
                                                " duren. Blijf geduldig en houd je doelen in zicht. Geef niet zomaar"
                                                ", soms kan het doel van de tegenstander zijn om ervoor te zorgen dat"
                                                " je opgeeft. \n### Omgaan met Moeilijke Tegenstanders\nBlijf kalm en"
                                                " professioneel, zelfs als de ander moeilijk doet. Probeer hun standp"
                                                "unt te begrijpen en zoek naar gemeenschappelijke grond.\n\n"
                                            ),
                                        },
                                    }
                                ],
                                "class": "",
                                "style": "",
                                "component": "column",
                            },
                            {
                                "_uid": "4dab16cb-07ac-4535-a6f1-fda4b55b1965",
                                "elements": [
                                    {
                                        "_uid": "deebcc4c-e86b-48e9-868f-98a1e3d966ba",
                                        "width": "450",
                                        "height": "750",
                                        "imageAlt": "",
                                        "language": "",
                                        "component": "HeroImage",
                                        "heroImage": {
                                            "id": 16413287,
                                            "alt": "",
                                            "name": "",
                                            "focus": "",
                                            "title": "",
                                            "source": "",
                                            "filename": (
                                                "https://a.storyblok.com/f/114930/1080x1920/0710ec92df/photo-for-blog-"
                                                "more-locations.png"
                                            ),
                                            "copyright": "",
                                            "fieldtype": "asset",
                                            "meta_data": {},
                                            "is_private": False,
                                            "is_external_url": False,
                                        },
                                        "imageTitle": "",
                                    }
                                ],
                                "component": "one_column",
                            },
                        ],
                        "component": "grid",
                    },
                    {
                        "_uid": "79855966-1b34-464f-a6bf-7cf44e014291",
                        "columns": [
                            {
                                "_uid": "e0a29798-18f3-4bea-a8e3-db362c6d5de7",
                                "elements": [
                                    {
                                        "_uid": "0dff690b-5af4-49ee-854e-6f8809c2e5bf",
                                        "width": "450",
                                        "height": "750",
                                        "imageAlt": "",
                                        "language": "",
                                        "component": "HeroImage",
                                        "heroImage": {
                                            "id": 16413470,
                                            "alt": "",
                                            "name": "",
                                            "focus": "",
                                            "title": "",
                                            "source": "",
                                            "filename": (
                                                "https://a.storyblok.com/f/114930/1080x1920/52f6e2d96e/blg-picture-"
                                                "all-lcatins.png"
                                            ),
                                            "copyright": "",
                                            "fieldtype": "asset",
                                            "meta_data": {},
                                            "is_private": False,
                                            "is_external_url": False,
                                        },
                                        "imageTitle": "",
                                    }
                                ],
                                "component": "one_column",
                            },
                            {
                                "_uid": "459701d0-d220-4403-a4fb-069b49656156",
                                "body": [
                                    {
                                        "_uid": "2c47c6d4-2c91-4c6c-9eb7-7413fdfe6290",
                                        "component": "markBlock",
                                        "markBlock": {
                                            "_uid": "89b03249-38c4-484f-8cd5-450701acf010",
                                            "html": (
                                                "<h2 id=\"onderhandelingsfouten-om-te-vermijden\">Onderhandelingsfout"
                                                "en om te Vermijden</h2>\n<h3 id=\"veelvoorkomende-fouten\">Veelvoork"
                                                "omende Fouten</h3>\n<p>Te snel toegeven,\nniet luisteren naar de and"
                                                "ere partij &amp;\ngebrek aan voorbereiding.</p>\n<h3 id=\"tips-om-de"
                                                "ze-fouten-te-vermijden\">Tips om Deze Fouten te Vermijden</h3>\n<p>Bl"
                                                "ijf gefocust en houd je doel voor ogen.\nLuister actief en stel vrage"
                                                "n.\nBereid je grondig voor en ken je feiten.</p>\n<h2 id=\"onderhand"
                                                "elen-in-verschillende-contexten\">Onderhandelen in Verschillende Con"
                                                "texten</h2>\n<h3 id=\"onderhandelen-in-zakelijke-context\">Onderhand"
                                                "elen in Zakelijke Context</h3>\n<p>In zakelijke onderhandelingen is "
                                                "het belangrijk om professioneel en doelgericht te blijven. Wees duid"
                                                "elijk over je verwachtingen en bereid om compromissen te sluiten.</p"
                                                ">\n<h3 id=\"concessies-doen-in-een-relatie\">Concessies Doen in een "
                                                "Relatie</h3>\n<p>In persoonlijke relaties kunnen onderhandelingen oo"
                                                "k voorkomen. Het is belangrijk om empathie te tonen en te streven na"
                                                "ar wederzijds begrip.</p>\n"
                                            ),
                                            "plugin": "markdown-html",
                                            "original": (
                                                "## Onderhandelingsfouten om te Vermijden\n### Veelvoorkomende Foute"
                                                "n\nTe snel toegeven,\nniet luisteren naar de andere partij &\ngebre"
                                                "k aan voorbereiding.\n### Tips om Deze Fouten te Vermijden\nBlijf g"
                                                "efocust en houd je doel voor ogen.\nLuister actief en stel vragen.\n"
                                                "Bereid je grondig voor en ken je feiten.\n## Onderhandelen in Versc"
                                                "hillende Contexten\n### Onderhandelen in Zakelijke Context\nIn zakel"
                                                "ijke onderhandelingen is het belangrijk om professioneel en doelgeri"
                                                "cht te blijven. Wees duidelijk over je verwachtingen en bereid om com"
                                                "promissen te sluiten.\n### Concessies Doen in een Relatie\nIn persoo"
                                                "nlijke relaties kunnen onderhandelingen ook voorkomen. Het is belang"
                                                "rijk om empathie te tonen en te streven naar wederzijds begrip.\n"
                                            ),
                                        },
                                    }
                                ],
                                "class": "",
                                "style": "",
                                "component": "column",
                            },
                        ],
                        "component": "grid",
                    },
                    {
                        "_uid": "7d8ab649-0dbc-400a-9be4-57ed08d90630",
                        "columns": [
                            {
                                "_uid": "d8267d15-77c7-4c7b-a2f9-73546baf61cf",
                                "body": [
                                    {
                                        "_uid": "dfab9645-c10b-4eea-adf3-97227bb369b1",
                                        "component": "markBlock",
                                        "markBlock": {
                                            "_uid": "162ce208-5ed5-47e8-9a03-52c843b8a03c",
                                            "html": (
                                                "<h2 id=\"de-rol-van-emoties-in-onderhandelingen\">De Rol van Emotie"
                                                "s in Onderhandelingen</h2>\n<h3 id=\"emotionele-intelligentie\">Emo"
                                                "tionele Intelligentie</h3>\n<p>Gebruik je emotionele intelligentie "
                                                "om je eigen emoties en die van anderen te begrijpen en te beheersen"
                                                ". Dit kan je helpen om effectiever te onderhandelen.</p>\n<h3 id=\""
                                                "omgaan-met-stress-en-druk\">Omgaan met Stress en Druk</h3>\n<p>Onde"
                                                "rhandelen kan stressvol zijn. Zorg ervoor dat je kalm blijft en nee"
                                                "m de tijd om na te denken voordat je reageert.</p>\n"
                                            ),
                                            "plugin": "markdown-html",
                                            "original": (
                                                "## De Rol van Emoties in Onderhandelingen\n### Emotionele Intellige"
                                                "ntie\nGebruik je emotionele intelligentie om je eigen emoties en d"
                                                "ie van anderen te begrijpen en te beheersen. Dit kan je helpen om e"
                                                "ffectiever te onderhandelen.\n### Omgaan met Stress en Druk\nOnderh"
                                                "andelen kan stressvol zijn. Zorg ervoor dat je kalm blijft en neem "
                                                "de tijd om na te denken voordat je reageert.\n"
                                            ),
                                        },
                                    }
                                ],
                                "class": "",
                                "style": "",
                                "component": "column",
                            },
                            {
                                "_uid": "db9362ae-d163-4883-9a78-c276a43d1154",
                                "elements": [
                                    {
                                        "_uid": "e3997b5d-2eda-407b-99c7-23fae3ce24d4",
                                        "width": "450",
                                        "height": "450",
                                        "imageAlt": "",
                                        "language": "",
                                        "component": "HeroImage",
                                        "heroImage": {
                                            "id": 16062517,
                                            "alt": "",
                                            "name": "",
                                            "focus": "",
                                            "title": "",
                                            "source": "",
                                            "filename": (
                                                "https://a.storyblok.com/f/114930/1080x1080/a45da3eb2a/elephant-room"
                                                "-blog.png"
                                            ),
                                            "copyright": "",
                                            "fieldtype": "asset",
                                            "meta_data": {},
                                            "is_private": False,
                                            "is_external_url": False,
                                        },
                                        "imageTitle": "",
                                    }
                                ],
                                "component": "one_column",
                            },
                        ],
                        "component": "grid",
                    },
                    {
                        "_uid": "9b079bf3-0847-4349-bb50-4552d8c264d2",
                        "component": "markBlock",
                        "markBlock": {
                            "_uid": "88ed0511-ec68-4952-bdca-87af0a88f7d2",
                            "html": (
                                "<p>Onderhandelen is een essentiële vaardigheid die in veel aspecten van het leven va"
                                "n pas komt. Door je goed voor te bereiden, actief te luisteren, en de juiste strateg"
                                "ieën te gebruiken, kun je als een baas onderhandelen en het maximale uit elke deal h"
                                "alen.</p>\n"
                            ),
                            "plugin": "markdown-html",
                            "original": (
                                "Onderhandelen is een essentiële vaardigheid die in veel aspecten van het leven van "
                                "pas komt. Door je goed voor te bereiden, actief te luisteren, en de juiste strategi"
                                "eën te gebruiken, kun je als een baas onderhandelen en het maximale uit elke deal h"
                                "alen."
                            ),
                        },
                    },
                    {
                        "_uid": "5d7f638c-5c02-497c-8068-dd44c31f72fc",
                        "columns": [
                            {
                                "_uid": "344a67a1-e132-4bc4-b37c-8c78643333c2",
                                "class": "",
                                "style": "",
                                "component": "action_button",
                                "button_link": "https://www.asq.global/blog",
                                "button_name": "Wil je nog meer lezen? Klik hier! ",
                                "button_type": "link",
                                "button_color": {
                                    "_uid": "d803010c-194a-40c2-805c-03910dad31a2",
                                    "color": "#75cbf3",
                                    "plugin": "native-color-picker",
                                },
                                "button_width": "",
                                "button_text_color": {
                                    "_uid": "b51559c8-b4a6-49e4-aabe-933e687e7ba9",
                                    "color": "#ffffff",
                                    "plugin": "native-color-picker",
                                },
                            }
                        ],
                        "component": "grid",
                    },
                ],
                "author": "Renee van Kesteren",
                "metadata": {
                    "_uid": "fe360652-c305-4835-8e3f-589422d816ce",
                    "title": "Hoe organiseer je een succesvolle vergadering?",
                    "plugin": "meta-fields",
                    "description": (
                        "Hebben jouw vergaderingen vaak geen structuur, duren ze te lang, of ben je voor het eerst v"
                        "erantwoordelijk voor het organiseren van een vergadering? Een goede voorbereiding is essent"
                        "ieel om vergaderingen efficiënt en effectief te laten verlopen. Hier lees je hoe je een ver"
                        "gadering organiseert en waarom dat belangrijk is.\n"
                    ),
                },
                "component": "articlePage",
                "thumbnail": {
                    "id": 16412785,
                    "alt": "",
                    "name": "",
                    "focus": "",
                    "title": "",
                    "source": "",
                    "filename": "https://a.storyblok.com/f/114930/1534x1069/bfa017f623/keizersgrachtkerk-2-kopie.png",
                    "copyright": "",
                    "fieldtype": "asset",
                    "meta_data": {},
                    "is_private": False,
                    "is_external_url": False,
                },
                "description": "",
                "is_featured": False,
            },
            "slug": "how-do-you-organize-a-successful-meeting",
            "full_slug": "how-to/how-do-you-organize-a-successful-meeting",
            "sort_by_date": None,
            "position": -1630,
            "tag_list": [],
            "is_startpage": False,
            "parent_id": 514162097,
            "meta_data": None,
            "group_id": "8f6d567e-04e8-4f2e-af5f-f9732f7d349b",
            "first_published_at": "2024-06-28T19:18:13.194Z",
            "release_id": None,
            "lang": "default",
            "path": None,
            "alternates": [],
            "default_full_slug": "how-to/how-do-you-organize-a-successful-meeting",
            "translated_slugs": [
                {
                    "path": "how-to/how-do-you-organize-a-successful-meeting",
                    "name": "How do you organize a successful meeting?",
                    "lang": "en",
                    "published": True,
                }
            ],
        }
    ],
    "cv": 1719819629,
    "rels": [],
    "links": [],
}

STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE = {
    'stories': [
        {
            'name': 'Social Discount',
            'created_at': '2024-06-18T08:37:17.887Z',
            'published_at': '2024-06-18T08:51:25.988Z',
            'alternates': [],
            'id': 511988665,
            'uuid': '1f082e00-6d12-4bdb-84bf-36543bdf1476',
            'content': {
                '_uid': '5d22ac38-b5bc-46b7-9f67-949ef81b8c2f',
                'block': [
                    {
                        'tag': '',
                        '_uid': '8352dea2-9f5e-4008-8155-8a0663fbea24',
                        'class': '',
                        'style': '',
                        'headline': 'Social Discount Aanvragen',
                        'component': 'Headline',
                    },
                    {
                        '_uid': 'a49455f1-b76d-4be4-9cc2-151c04260432',
                        'component': 'markBlock',
                        'markBlock': {
                            '_uid': '7ff47863-d85b-4cb6-842d-66b136f5c545',
                            'html': (
                                '<p>Bij een aantal locaties op ASQ Global.nl is het al mogelijk om te boeken met social '
                                'discount, het percentage van deze discount kan door de verhuurder worden gekozen. Elke'
                                ' verhuurder op ASQ Global heeft de mogelijkheid om social discount bij hun locatie in te '
                                'stellen. Heb je nog geen social discount, maar wil je dit wel aanbieden? Laat het ons '
                                'dan weten: <a href="mailto:help@asq.global">help@asq.global</a>. De optie voor social '
                                'discount is altijd zichtbaar op de website en elke huurder kan dit, als zij denken '
                                'hier recht op te hebben, aanvinken tijdens het boeken.</p>\n'
                            ),
                            'plugin': 'markdown-html',
                            'original': (
                                'Bij een aantal locaties op ASQ Global.nl is het al mogelijk om te boeken met social '
                                'discount, het percentage van deze discount kan door de verhuurder worden gekozen. '
                                'Elke verhuurder op ASQ Global heeft de mogelijkheid om social discount bij hun locatie in '
                                'te stellen. Heb je nog geen social discount, maar wil je dit wel aanbieden? Laat het '
                                'ons dan weten: [help@asq.global](mailto:help@asq.global). De optie voor social discount '
                                'is altijd zichtbaar op de website en elke huurder kan dit, als zij denken hier recht '
                                'op te hebben, aanvinken tijdens het boeken.'
                            ),
                        },
                    },
                    {
                        '_uid': 'eb750afe-2b66-4edb-ab6d-037c153693b1',
                        'component': 'markBlock',
                        'markBlock': {
                            '_uid': '7bf4d06f-ab97-4d11-b812-2b12878e5b17',
                            'html': '<p>Zie hieronder een voorbeeld van een ASQ Global locatie met social discount.</p>\n',
                            'plugin': 'markdown-html',
                            'original': 'Zie hieronder een voorbeeld van een ASQ Global locatie met social discount.',
                        },
                    },
                    {
                        '_uid': 'f2a1a6e6-3158-4d41-859b-fb4bfba5a608',
                        'width': '450',
                        'height': '200',
                        'imageAlt': 'Social Discount Selection',
                        'language': 'nl',
                        'component': 'HeroImage',
                        'heroImage': {
                            'id': 16273156,
                            'alt': '',
                            'name': '',
                            'focus': '',
                            'title': '',
                            'source': '',
                            'filename': (
                                'https://a.storyblok.com/f/114930/451x186/d32638a93c/social-discount-selection.png'
                            ),
                            'copyright': '',
                            'fieldtype': 'asset',
                            'meta_data': {},
                            'is_private': False,
                            'is_external_url': False,
                        },
                        'imageTitle': 'Social Discount Selection',
                    },
                    {
                        '_uid': 'ce3752ac-22d1-4cf1-a2d3-678d6b14bc2f',
                        'component': 'markBlock',
                        'markBlock': {
                            '_uid': '4782a9b2-d87a-4337-be57-a9e57b791b43',
                            'html': (
                                '<h2 id="hoe-krijg-je-sociale-korting-">Hoe krijg je sociale korting?</h2>\n<p>Zoals je'
                                ' hierboven kunt zien heeft deze verhuurder gekozen voor 70% korting. Een verhuurder'
                                ' mag zelf bepalen hoe hoog de korting is. De verhuurder mag ook zelf beslissen wanneer'
                                ' een huurder gebruik mag maken van deze korting. Klik je op social discount? Dan staat'
                                ' er aan welke voorwaarden je moet voldoen om recht te hebben op social discount. Je'
                                ' kunt, als je denkt dat je aan de voorwaarden voldoet, deze optie toepassen voordat je'
                                ' je boeking aanvraagt. Een locatie kan zelf aangeven aan welke voorwaarden een huurder'
                                ' moet voldoen om deze social discount te mogen gebruiken. Let op: gebruik deze social '
                                'discount enkel als je hier als locatie recht op hebt. ASQ Global en de verhuurder '
                                'controleren zelf de huurder die social discount aanvraagt. Als je hier geen recht op '
                                'blijkt te hebben zullen we je alsnog verzoeken om het volledige bedrag te betalen.'
                                '</p>\n<p>Bij deze locatie staat er bijvoorbeeld: &#39;Kom je uit het verzorgingsgebied'
                                ' van deze locatie? Kan je aantonen dat je het normale tarief niet kan betalen en past'
                                ' wat je wilt binnen de sociale buurtfunctie van deze locatie? Zie de afbeelding '
                                'hieronder.</p>\n'
                            ),
                            'plugin': 'markdown-html',
                            'original': (
                                "## Hoe krijg je sociale korting?\n\nZoals je hierboven kunt zien heeft deze verhuurder"
                                " gekozen voor 70% korting. Een verhuurder mag zelf bepalen hoe hoog de korting is. De"
                                " verhuurder mag ook zelf beslissen wanneer een huurder gebruik mag maken van deze "
                                "korting. Klik je op social discount? Dan staat er aan welke voorwaarden je moet "
                                "voldoen om recht te hebben op social discount. Je kunt, als je denkt dat je aan de "
                                "voorwaarden voldoet, deze optie toepassen voordat je je boeking aanvraagt. Een locatie"
                                " kan zelf aangeven aan welke voorwaarden een huurder moet voldoen om deze social "
                                "discount te mogen gebruiken. Let op: gebruik deze social discount enkel als je hier "
                                "als locatie recht op hebt. ASQ Global en de verhuurder controleren zelf de huurder die "
                                "social discount aanvraagt. Als je hier geen recht op blijkt te hebben zullen we je "
                                "alsnog verzoeken om het volledige bedrag te betalen.\n\nBij deze locatie staat er "
                                "bijvoorbeeld: 'Kom je uit het verzorgingsgebied van deze locatie? Kan je aantonen "
                                "dat je het normale tarief niet kan betalen en past wat je wilt binnen de sociale "
                                "buurtfunctie van deze locatie? Zie de afbeelding hieronder."
                            ),
                        },
                    },
                    {
                        '_uid': 'b2c2071b-e50b-456e-af15-ffa851fffd33',
                        'width': '450',
                        'height': '200',
                        'imageAlt': 'Social Discount Description',
                        'language': 'nl',
                        'component': 'HeroImage',
                        'heroImage': {
                            'id': 16273190,
                            'alt': '',
                            'name': '',
                            'focus': '',
                            'title': '',
                            'source': '',
                            'filename': (
                                'https://a.storyblok.com/f/114930/430x231/5e118d2441/social-discount-description.png'
                            ),
                            'copyright': '',
                            'fieldtype': 'asset',
                            'meta_data': {},
                            'is_private': False,
                            'is_external_url': False,
                        },
                        'imageTitle': 'Social Discount Description',
                    },
                    {
                        '_uid': '6e75ec43-7418-40ac-b331-c91a3fd13b9b',
                        'component': 'markBlock',
                        'markBlock': {
                            '_uid': 'e8c3ab20-8ce6-4b75-af4f-28a50dcacfa8',
                            'html': (
                                '<p>Klik op de groene knop &#39;Ga door&#39; als je de korting bij de locatie wilt '
                                'gebruiken.</p>\n'
                            ),
                            'plugin': 'markdown-html',
                            'original': (
                                "Klik op de groene knop 'Ga door' als je de korting bij de locatie wilt gebruiken."
                            ),
                        },
                    },
                ],
                'author': 'Oleksii Brechko',
                'metadata': {
                    '_uid': 'bb5167bf-1432-4b69-be8b-780ee0cb7208',
                    'title': 'Social Discount',
                    'plugin': 'meta-fields',
                    'description': 'Social Discount Aanvragen FAQ',
                },
                'component': 'articlePage',
                'thumbnail': {
                    'id': None,
                    'alt': None,
                    'name': '',
                    'focus': None,
                    'title': None,
                    'source': None,
                    'filename': '',
                    'copyright': None,
                    'fieldtype': 'asset',
                    'meta_data': {},
                },
                'description': '',
                'is_featured': False,
            },
            'slug': 'social-discount',
            'full_slug': 'helpdesk/general/social-discount',
            'default_full_slug': 'helpdesk/general/social-discount',
            'sort_by_date': None,
            'position': 0,
            'tag_list': [],
            'is_startpage': False,
            'parent_id': 511988657,
            'meta_data': None,
            'group_id': '17e7c171-43f4-462d-b867-8dacc2c1b382',
            'first_published_at': '2024-06-18T08:51:25.988Z',
            'release_id': None,
            'lang': 'default',
            'path': None,
            'translated_slugs': [
                {
                    'path': 'helpdesk/general/social-discount',
                    'name': 'Social Discount',
                    'lang': 'en',
                    'published': True,
                }
            ],
        }
    ]
}
