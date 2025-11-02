"""
backend.apps.calendar.stores.calendar_client
"""

import datetime
import functools
from typing import Dict, Optional, Union

import asyncio
import uvloop
from dateutil import parser

from buildpg import funcs
from pycronofy import Client

from backend.apps.account.models import AccountModel
from backend.apps.base.protocols import IntroProtocol, GraphIntroProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.models import MultipleCalendarClientsModel
from backend.apps.calendar.stores.protocols import (
    CalendarClientProtocol,
    SingleSpaceCalendarAccessProtocol,
    MultipleSpaceCalendarAccessProtocol,
    CalendarClientsProtocol,
    CalendarsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


def cipher_token(token: Optional[str]) -> Optional[str]:
    """
    Cipher calendar token before saving to the database.
    """

    if not token:
        return None

    reversed_token = token[::-1]
    first_half, second_half = (
        reversed_token[: len(reversed_token) // 2],
        reversed_token[len(reversed_token) // 2 :],
    )
    return ''.join([second_half, first_half])


def decipher_token(token: Optional[str]) -> Optional[str]:
    """
    De-cipher calendar token from the database.
    """

    if not token:
        return None

    first_half, second_half = (
        token[: len(token) // 2],
        token[len(token) // 2 :],
    )
    return ''.join([second_half, first_half])[::-1]


class CalendarClient(Flowable, SQLReadingMixin):
    """
    SingleSpaceCalendarAccessProtocol |
    DBConnectedProtocol |
    ExtractedCalendarRequestFieldsProtocol |
    IntroProtocol |
    GraphIntroProtocol -> ( CalendarClient ) -> CalendarClientProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/saved_tokens.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_calendar_request_fields: ExtractedCalendarRequestFieldsProtocol
    _graph_intro: GraphIntroProtocol
    _intro: IntroProtocol
    _single_space_calendar_access: SingleSpaceCalendarAccessProtocol

    # States
    _requests_made: int = 0
    _access_token: Optional[str] = None
    _refresh_token: Optional[str] = None
    _token_expiration: Optional[Union[str, datetime.datetime]] = None

    def is_active(self) -> bool:
        """
        Define the component readiness.
        """

        return (
            hasattr(self, '_db_connected')
            and hasattr(self, '_single_space_calendar_access')
            and hasattr(self, '_extracted_calendar_request_fields')
        )

    async def output(self) -> CalendarClientProtocol:
        """
        Producing strongly typed output for other step-components
        """

        loop = asyncio.get_event_loop()
        account: AccountModel = self._request.get('account')
        account_id = account.account_id if account else None
        request_fields = (
            self._extracted_calendar_request_fields.calendar_request_fields
        )
        auth_code = request_fields.auth_code

        try:
            client = Client(
                client_id=settings.CRONOFY_CLIENT_ID,
                client_secret=settings.CRONOFY_CLIENT_SECRET,
                data_center=settings.CRONOFY_DATA_CENTER,
            )
        except Exception as exc:
            logger.error(
                f'Error in new calendar client initialization\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_text=str(exc),
            ) from exc

        if auth_code is not None and not self._requests_made:
            # first even request to the component with the auth code provided
            try:
                # try to get new auth tokens using the auth code provided
                await self._get_new_tokens_from_auth_code(
                    client, loop, auth_code, account_id
                )
            except Exception as exc:
                logger.warning(
                    'Calendar CLI: Request for new tokens by the auth code has failed'
                )
                logger.warning(exc)
                # in case of failure try to use tokens from the database as a backup
                await self._use_existing_tokens(client, loop, account_id)
        elif auth_code and self._requests_made:
            # duplicated request to the component with the expired auth code
            # use client tokens generated from the first request
            client.auth.access_token = self._access_token
            client.auth.refresh_token = self._refresh_token
            client.auth.token_expiration = self._token_expiration
        else:
            # use tokens from the database if no auth code is provided
            await self._use_existing_tokens(client, loop, account_id)

        self._requests_made += 1
        return CalendarClientProtocol(client=client)

    async def _use_existing_tokens(
        self, client: Client, loop: uvloop.Loop, account_id: Optional[int]
    ) -> None:
        """
        Get existing tokens from the SingleSpaceCalendarAccessProtocol.
        If tokens are expired execute a refresh call to the calendar API and save new tokens to the database.
        """

        single_space_calendar_access = (
            self._single_space_calendar_access.access_details
        )

        if not single_space_calendar_access:
            return

        client.auth.access_token = decipher_token(
            single_space_calendar_access.access_token
        )
        client.auth.refresh_token = decipher_token(
            single_space_calendar_access.refresh_token
        )
        client.auth.token_expiration = (
            single_space_calendar_access.token_expiration
        )

        is_authorization_expired = False

        # check the tokens validity
        try:
            if all([client.auth.access_token, client.auth.refresh_token]):
                is_authorization_expired = await loop.run_in_executor(
                    None, client.is_authorization_expired
                )

            # refresh tokens if expired
            if is_authorization_expired:
                auth = await loop.run_in_executor(
                    None, client.refresh_authorization
                )

                if auth:
                    await self._save_new_tokens_to_database(
                        auth,
                        account_id,
                        profile_info={
                            'profile_id': single_space_calendar_access.profile_id,
                            'provider_name': single_space_calendar_access.provider_name.value,
                            'provider_service': single_space_calendar_access.provider_service,
                        },
                    )
        except Exception as exc:
            logger.error(
                f'Error in using existing tokens for calendar client\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_text=str(exc),
            ) from exc

    async def _save_new_tokens_to_database(
        self,
        auth: Dict[str, str],
        account_id: Optional[int],
        profile_info: Dict[str, str],
    ) -> None:
        """
        Save new fetched tokens to the database.
        """

        access_token = auth.get('access_token')
        refresh_token = auth.get('refresh_token')
        token_expiration = auth.get('token_expiration')
        expires_in = (
            parser.parse(token_expiration) if token_expiration else None
        )
        space_id = (
            self._extracted_calendar_request_fields.calendar_request_fields.space_id
        )

        sql_values = {
            'access_token': funcs.cast(cipher_token(access_token), 'varchar'),
            'account_id': funcs.cast(account_id, 'int'),
            'profile_id': funcs.cast(
                profile_info.get('profile_id'), 'varchar'
            ),
            'provider_name': funcs.cast(
                profile_info.get('provider_name'), 'varchar'
            ),
            'provider_service': funcs.cast(
                profile_info.get('provider_service'), 'varchar'
            ),
            'refresh_token': funcs.cast(
                cipher_token(refresh_token), 'varchar'
            ),
            'space_id': funcs.cast(space_id, 'int'),
            'token_expiration': funcs.cast(expires_in, 'timestamptz'),
        }

        try:
            await self.run_query('execute_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_text=str(exc),
            ) from exc

    async def _get_new_tokens_from_auth_code(
        self,
        client: Client,
        loop: uvloop.Loop,
        auth_code: str,
        account_id: Optional[int],
    ) -> None:
        """
        Obtain new tokens from the calendar API using auth code (if provided).
        Note! The auth code has short lifetime and can be expired.
        """

        auth = await loop.run_in_executor(
            None,
            functools.partial(
                client.get_authorization_from_code,
                code=auth_code,
                redirect_uri=f'{settings.SITE_URL}{settings.CALENDAR_AUTH_REDIRECT_URL}',
            ),
        )

        profile_info = await self._get_profile_info(client, loop)

        if auth:
            await self._save_new_tokens_to_database(
                auth, account_id, profile_info=profile_info
            )
            self._access_token = auth.get('access_token')
            self._refresh_token = auth.get('refresh_token')
            self._token_expiration = auth.get('token_expiration')

    async def _get_profile_info(
        self, client: Client, loop: uvloop.Loop
    ) -> Dict[str, str]:
        """
        Get calendar user profile info related to the selected provider_name.
        """

        profiles = await loop.run_in_executor(None, client.list_profiles)
        provider_name = (
            self._extracted_calendar_request_fields.calendar_request_fields.provider_name.value
        )
        profile_info = {
            'profile_id': None,
            'provider_service': None,
            'provider_name': provider_name,
        }

        for profile in profiles:
            if profile.get('provider_name') == provider_name and profile.get(
                'profile_connected'
            ):
                profile_info['profile_id'] = profile.get('profile_id')
                profile_info['provider_service'] = profile.get(
                    'provider_service'
                )
        return profile_info


class CalendarClients(Flowable, SQLReadingMixin):
    """
    MultipleSpaceCalendarAccessProtocol |
    CalendarsProtocol |
    DBConnectedProtocol -> ( CalendarClients ) -> CalendarClientsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/updated_tokens.sql'

    # Inputs
    _calendars: CalendarsProtocol
    _db_connected: DBConnectedProtocol
    _multiple_space_calendar_access: MultipleSpaceCalendarAccessProtocol

    # State
    _raise_error: bool

    def __init__(self, raise_error: bool = True, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._raise_error = raise_error

    async def output(self) -> CalendarClientsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        loop = asyncio.get_event_loop()
        clients = []
        multiple_access_details_list = (
            self._multiple_space_calendar_access.access_details
        )
        calendars = self._calendars.calendars

        if not multiple_access_details_list or not calendars:
            # no destination for export
            return CalendarClientsProtocol(clients=[])

        space_calendar_access_id_calendar_mapping = {
            calendar.space_calendar_access_id: calendar
            for calendar in calendars
        }

        for access_details in multiple_access_details_list:
            access_token = decipher_token(access_details.access_token)
            refresh_token = decipher_token(access_details.refresh_token)
            token_expiration = access_details.token_expiration
            is_authorization_expired = False
            calendar = space_calendar_access_id_calendar_mapping.get(
                access_details.space_calendar_access_id
            )
            if not calendar:
                # no destination for export, continue iteration
                continue

            try:
                client = Client(
                    client_id=settings.CRONOFY_CLIENT_ID,
                    client_secret=settings.CRONOFY_CLIENT_SECRET,
                    data_center=settings.CRONOFY_DATA_CENTER,
                    access_token=access_token,
                    refresh_token=refresh_token,
                    token_expiration=token_expiration,
                )

                if all([access_token, refresh_token]):
                    is_authorization_expired = await loop.run_in_executor(
                        None, client.is_authorization_expired
                    )

                if is_authorization_expired:
                    auth = await loop.run_in_executor(
                        None, client.refresh_authorization
                    )

                    if auth:
                        await self._save_new_tokens_to_database(
                            auth, access_details.space_calendar_access_id
                        )

                clients.append(
                    MultipleCalendarClientsModel.model_validate(
                        {'client': client, 'calendar_id': calendar.calendar_id}
                    )
                )
            except Exception as exc:
                """
                Do not raise an exception here because CalendarClients component is being used in the important
                flows (making a booking or availability management) and thus must not block the flow. Just issue a
                warning that client was not initialized.

                TODO: Notify admins or user?
                """
                logger.warning(
                    f'Client for external calendar with ID {calendar.calendar_id} was not initialized correctly'
                )
                logger.warning(str(exc))
        return CalendarClientsProtocol(clients=clients)

    async def _save_new_tokens_to_database(
        self, auth: Dict[str, str], space_calendar_access_id: Optional[int]
    ) -> None:
        """
        Save new calendar access tokens to the database.
        """

        access_token = auth.get('access_token')
        refresh_token = auth.get('refresh_token')
        token_expiration = auth.get('token_expiration')
        expires_in = (
            parser.parse(token_expiration) if token_expiration else None
        )

        if all(
            [
                space_calendar_access_id,
                access_token,
                refresh_token,
                token_expiration,
            ]
        ):
            sql_values = {
                'access_token': funcs.cast(
                    cipher_token(access_token), 'varchar'
                ),
                'refresh_token': funcs.cast(
                    cipher_token(refresh_token), 'varchar'
                ),
                'space_calendar_access_id': funcs.cast(
                    space_calendar_access_id, 'int'
                ),
                'token_expiration': funcs.cast(expires_in, 'timestamptz'),
            }

            try:
                await self.run_query('execute_b', **sql_values)
            except Exception as exc:
                logger.error(
                    f'Error saving new tokens to database\n'
                    f'Component: {self.__class__.__name__}\n'
                    f'Error: {str(exc)}'
                )

                if self._raise_error:
                    raise exceptions.RecordUpdatingError(
                        entity='calendar_clients',
                        error_type=exceptions.ErrorTypes.SYSTEM,
                        error_text=str(exc),
                    ) from exc
