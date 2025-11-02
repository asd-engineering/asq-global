"""
backend.apps.organisation_bank.stores.specific_organisation_bank_data
"""

from datetime import datetime
from typing import Dict, Any

import xmltodict
from aiohttp import ClientError
from aiohttp import ClientSession
from lxml import etree as ET  # nosec
from buildpg import Values, funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.organisation_bank.models import OrganisationBank
from backend.apps.organisation_bank.stores.protocols import (
    SpecificOrganisationBankDataProtocol,
)
from backend.apps.organisation_bank.validators.protocols import (
    ValidatedOrganisationBankFieldsProtocol,
    ValidatedPreviousRequestProtocol,
)
from backend.apps.role.role_type import RoleType

# from backend.main import logger
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.requests_mocks import get_mocked_bluem_response


class SpecificOrganisationBankData(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ValidatedPreviousRequestProtocol |
    ValidatedOrganisationBankFieldsProtocol ->
    ( SpecificOrganisationBankData ) -> SpecificOrganisationBankDataProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/organisation_bank/queries/specific_organisation_bank_data.sql'
    )
    BLUEM_BASE_URL = settings.BLUEM_BASE_URL
    BLUEM_REUEST_FUNCTION = settings.BLUEM_REUEST_FUNCTION
    BLUEM_REQUEST_TYPE = settings.BLUEM_REQUEST_TYPE
    BLUEM_SENDER_ID = settings.BLUEM_SENDER_ID
    BLUEM_ID = settings.BLUEM_ID
    BLUEM_ACCESS_TOKEN = settings.BLUEM_ACCESS_TOKEN

    # Inputs
    _db_connected: DBConnectedProtocol
    _valid_organisation_bank_fields: ValidatedOrganisationBankFieldsProtocol
    _valid_previous_request: ValidatedPreviousRequestProtocol

    async def create_payload(
        self, iban_number: str, bank_ascription: str, organisation_id: int
    ) -> str:
        """
        Create payload for IBANCheckTransactionRequest, in xml format
        Example of payload:

        <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
         <IBANCheckInterface xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
           type="TransactionRequest" mode="direct" senderID="S1284" version="1.0"
           createDateTime="2019-06-27T12:00:12.000Z" messageCount="1"
           xsi:noNamespaceSchemaLocation="../IBANCheckInterface.xsd">
             <IBANCheckTransactionRequest>
              <IBAN>NL59INGB0748545824</IBAN>
              <AssumedName>Zeland</AssumedName>
              <DebtorReference>12345678</DebtorReference>
             </IBANCheckTransactionRequest>
            </IBANCheckInterface>
        """

        created_date_time = (
            f'{datetime.utcnow():%Y-%m-%dT%H:%M:%S.%f}'[:-3] + 'Z'
        )
        nsmap = {'xsi': 'http://www.w3.org/2001/XMLSchema-instance'}
        root = ET.Element(
            'IBANCheckInterface',
            type='TransactionRequest',
            mode='direct',
            senderID=self.BLUEM_SENDER_ID,
            version='1.0',
            createDateTime=created_date_time,
            messageCount='1',
            nsmap=nsmap,
        )

        iban_check_transaction_request = ET.SubElement(
            root, 'IBANCheckTransactionRequest'
        )
        ET.SubElement(
            iban_check_transaction_request, 'IBAN'
        ).text = iban_number
        ET.SubElement(
            iban_check_transaction_request, 'AssumedName'
        ).text = bank_ascription
        ET.SubElement(
            iban_check_transaction_request, 'DebtorReference'
        ).text = str(organisation_id)

        return ET.tostring(root)

    async def check_iban_data(
        self, iban: str, bank_ascription: str, organisation_id: int
    ) -> bytes:
        """
        Check validity of IBAN number and bank_ascription
        which were received from user via BLUEM API
        """

        _query = f'?token={self.BLUEM_ACCESS_TOKEN}'
        url = f'{self.BLUEM_BASE_URL}{self.BLUEM_REUEST_FUNCTION}{_query}'
        current_year = f'{datetime.now():%Y}'
        current_month = f'{datetime.now():%m}'
        current_day = f'{datetime.now():%d}'
        current_hour = f'{datetime.now():%H}'
        current_minute = f'{datetime.now():%M}'
        current_second = f'{datetime.now():%S}'

        filename = (
            f'{self.BLUEM_REQUEST_TYPE}-{self.BLUEM_SENDER_ID}-{self.BLUEM_ID}-'
            f'{current_year}{current_month}{current_day}{current_hour}{current_minute}{current_second}000.xml'
        )
        gmt_date = f'{datetime.utcnow():%a, %d %b %Y %H:%M:%S GMT}'
        headers = {
            'Accept': 'application/xml',
            'Content-Type': 'application/xml;type=INX;charset=UTF-8',
            'SenderID': self.BLUEM_SENDER_ID,
            'type': self.BLUEM_REQUEST_TYPE,
            'x-ttrs-files-count': '1',
            'x-ttrs-filename': filename,
            'x-ttrs-date': gmt_date,
        }

        payload = await self.create_payload(
            iban, bank_ascription, organisation_id
        )

        if not settings.TEST_MODE:
            async with ClientSession(headers=headers) as _session:
                try:
                    async with _session.post(url, data=payload) as _response:
                        status_code = _response.status
                        response = await _response.content.read()
                except ClientError as exc:
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.VALIDATION,
                        entity=self.__class__.__name__,
                        error_text=str(exc),
                    ) from exc
                if status_code != 200:
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.VALIDATION,
                        entity=self.__class__.__name__,
                        error_text='BLUEM response status code is incorrect',
                        error_meta={
                            'response_code': status_code,
                            'response': response.decode(),
                        },
                    )
        else:
            response = get_mocked_bluem_response()
        return response

    @staticmethod
    async def parse_bluem_json_result(xml_result: bytes) -> Dict[str, Any]:
        """
        Parsing success result from BLUEM API as json.
        Preparing data for storing in DB
        """

        response_as_order_dict = xmltodict.parse(xml_result)
        iban_check_interface = response_as_order_dict.get(
            'IBANCheckInterface', {}
        )
        iban_check_transaction_response = iban_check_interface.get(
            'IBANCheckTransactionResponse', {}
        )

        organisation_bank_info = {
            'assumed_name': iban_check_transaction_response.get('AssumedName'),
            'iban': iban_check_transaction_response.get('IBAN'),
        }

        iban_check_result = iban_check_transaction_response.get(
            'IBANCheckResult', {}
        )
        organisation_bank_info['iban_result'] = iban_check_result.get(
            'IBANResult'
        )
        organisation_bank_info['name_result'] = iban_check_result.get(
            'NameResult'
        )
        organisation_bank_info['account_status'] = iban_check_result.get(
            'AccountStatus'
        )

        account_details = iban_check_transaction_response.get(
            'AccountDetails', {}
        )
        organisation_bank_info['account_type'] = account_details.get(
            'AccountType'
        )
        organisation_bank_info['is_joined_account'] = account_details.get(
            'IsJointAccount'
        )
        organisation_bank_info['country_name'] = account_details.get(
            'CountryName'
        )

        return organisation_bank_info

    async def output(self) -> SpecificOrganisationBankDataProtocol:
        """
        Producing strongly typed output for other step-components
        - Always store the data in the database;
        - By default is_valid is false;
        - after proper validation of the IBAN we set it to is_valid = true in case of success;
        - always store xml so administrator can set is_valid to true in case we need to.
        """

        self._validate()

        iban = self._valid_organisation_bank_fields.iban
        bank_ascription = self._valid_organisation_bank_fields.bank_ascription

        account: AccountModel = self._request.get('account')
        organisation_id = account.organisation_id

        try:
            xml_result = await self.check_iban_data(
                iban, bank_ascription, organisation_id
            )
            fields_to_store = await self.parse_bluem_json_result(xml_result)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_key='bluem.external_error',
                error_text=str(exc),
                error_meta={
                    'iban': iban,
                    'bank_ascription': bank_ascription,
                    'organisation_id': organisation_id,
                },
            ) from exc

        sql_values = self._prepare_sql_values(
            fields_to_store=fields_to_store, xml_result=xml_result
        )
        fields_data = sql_values.pop('fields_data')

        try:
            organisation_bank = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'fields': fields_data},
            ) from exc
        else:
            return SpecificOrganisationBankDataProtocol(
                organisation_bank_info=OrganisationBank(**organisation_bank)
                if organisation_bank
                else None,
            )

    def _prepare_sql_values(
        self, fields_to_store: Dict[str, Any], xml_result: bytes
    ) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        account_id = funcs.cast(account.account_id, 'int')

        is_active = fields_to_store.get('account_status') == 'ACTIVE'
        # if not is_active:
        #     logger.debug(
        #         f'IBAN and bank ascription were not active: {fields_to_store["account_status"]}'
        #     )
        #     raise exceptions.RequestDataError(
        #         error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
        #         entity='iban',
        #         error_key='iban.not_active',
        #         error_text='IBAN is not active',
        #         error_meta={'iban': iban},
        #     )

        # TODO: Handle UNKNOWN organisation status in the future.
        # is_organisation_type = (
        #     True
        #     if fields_to_store.get('account_type') in ('ORGANISATION', 'UNKNOWN')
        #     else False
        # )
        # if not is_organisation_type:
        #     logger.debug(
        #         f'Incorrect IBAN type: {fields_to_store["account_type"]}'
        #     )
        #     raise exceptions.RequestDataError(
        #         error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
        #         entity='iban',
        #         error_key='iban.incorrect_type',
        #         error_text='IBAN has incorrect account type',
        #         error_meta={'iban': iban},
        #     )

        # is_mapped = (
        #     True if fields_to_store.get('name_result') == 'MATCHING' else False
        # )
        # if not is_mapped:
        #     logger.debug(
        #         f'IBAN and bank ascription were not matched: {fields_to_store["name_result"]}'
        #     )
        #     raise exceptions.RequestDataError(
        #         error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
        #         entity='iban',
        #         error_key='iban.unknown',
        #         error_text='Unknown IBAN number, or it was not mapped on bank ascription',
        #         error_meta={'iban': iban},
        #     )

        is_joined_account_bool = (
            fields_to_store.get('is_joined_account') == 'true'
        )

        fields_data = {
            'bank_ascription': funcs.cast(
                fields_to_store.get('assumed_name'), 'varchar'
            ),
            'iban': funcs.cast(fields_to_store.get('iban'), 'varchar'),
            'account_type': funcs.cast(
                fields_to_store.get('account_type'), 'varchar'
            ),
            'is_joined_account': funcs.cast(is_joined_account_bool, 'boolean'),
            'country_name': funcs.cast(
                fields_to_store.get('country_name'), 'varchar'
            ),
            'is_active': funcs.cast(is_active, 'boolean'),
            'bluem_info': funcs.cast(xml_result.decode('utf-8'), 'xml'),
        }
        values = Values(**fields_data)

        return {
            'account_id': account_id,
            'fields_data': fields_data,
            'values': values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        organisation_id = account.organisation_id
        if not organisation_id:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='organisation_id.not_exist',
                error_text='The vendor has no organisation created',
                error_meta={'account': account.model_dump()},
            )

        role = account.role_type
        if role != RoleType.OWNER.value:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_key='role_type.not_valid',
                error_text='Only user with role `OWNER` can add organisation bank details',
                error_meta={'account': account.model_dump()},
            )
