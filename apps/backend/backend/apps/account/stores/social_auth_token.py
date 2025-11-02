"""
backend.apps.account.stores.social_auth_token
"""

from typing import Any, Dict

from buildpg import funcs
from httpx import ConnectTimeout

from backend.apps.account.extractors.protocols import (
    ExtractedSocialNetworkProtocol,
    ExtractedSocialRegistrationPayloadProtocol,
)
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import AccountModel
from backend.apps.account.social_network_clients import (
    NETWORK_CLIENTS,
    LinkedinClient,
)
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.account.types import LocaleType, UserEventPermissionType
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class SocialAuthToken(Flowable, SQLReadingMixin, AccountMixin):
    """
    DBConnectedProtocol |
    ExtractedSocialNetworkProtocol |
    ExtractedSocialRegistrationPayloadProtocol -> (
        SocialAuthToken
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/account_with_social_network.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_social_network: ExtractedSocialNetworkProtocol
    _extracted_social_registration_payload: ExtractedSocialRegistrationPayloadProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        client = NETWORK_CLIENTS.get(
            self._extracted_social_network.network.value, {}
        ).get('client')
        redirect_url_parameter = (
            NETWORK_CLIENTS.get(
                self._extracted_social_network.network.value, {}
            )
            .get('redirect_url_additional_parameters', {})
            .get(
                self._extracted_social_registration_payload.registration_payload.auth_flow.value,
                '',
            )
        )

        try:
            client_access_token, data = await client.get_access_token(
                code=self._extracted_social_registration_payload.registration_payload.token,
                # redirect_uri must be the same as in SocialAuthorizationUrl component
                # otherwise the external API will issue a 400 error (`invalid_grant`)
                # https://asq.global?authPopup=sign-up
                redirect_uri=f'{settings.SITE_URL}/{redirect_url_parameter}',
            )
        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_text=str(exc),
            ) from exc

        client.access_token = client_access_token

        social_info_fields = (
            'email',
            'first_name',
            'last_name',
            'picture',
            'locale',
        )

        try:
            user, info = (
                await client.user_info_with_email()
                if isinstance(client, LinkedinClient)
                else await client.user_info()
            )
        except (KeyError, IndexError, exceptions.NotFoundError) as exc:
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except ConnectTimeout as exc:
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                error_key='google.connection_error',
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        email_verified = True
        user_info = {f: getattr(user, f, None) for f in social_info_fields}
        user_info.update(
            {
                'social_networks': {
                    self._extracted_social_network.network.value: user.id
                },
                'email_verified': email_verified,
            }
        )
        sql_values = self._prepare_sql_values(user_info=user_info)

        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'fields': user_info},
            ) from exc

        account_dict = dict(account)
        cache = self._request.app['redis']
        data = await self._account_with_tokens(cache, account_dict)

        # TODO: How to delete previous tokens?

        if account_dict.get('is_created', False):
            # Send welcome email only after signup
            await self.send_welcome_email(
                account_dict,
                self._request,
                user_info.get('email'),
                cache=cache,
            )

        return AccountProtocol(account=AccountModel(**data))

    def _prepare_sql_values(self, user_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        # space_type_selector_enabled_timestamp = (
        #     settings.USER_EVENT_PERMISSION_START_DATES.get(
        #         UserEventPermissionType.ALLOWED_TO_SET_SPACE_BOOKING_TYPES,
        #         '',
        #     )
        # )
        # space_calendar_sync_timestamp = settings.USER_EVENT_PERMISSION_START_DATES.get(
        #     UserEventPermissionType.ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC, ''
        # )
        paid_bookings_cancellation_timestamp = settings.USER_EVENT_PERMISSION_START_DATES.get(
            UserEventPermissionType.ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR,
            '',
        )

        social_network_locale_upper = (
            user_info.get('locale', '') or ''
        ).upper()

        # if social network locale is different from (EN, NL) then apply NL
        if (
            not social_network_locale_upper
            or social_network_locale_upper
            not in (
                LocaleType.EN.value,
                LocaleType.NL.value,
            )
        ):
            social_network_locale_upper = LocaleType.NL.value

        email = funcs.cast(user_info.get('email'), 'varchar')
        first_name = funcs.cast(user_info.get('first_name'), 'varchar')
        last_name = funcs.cast(user_info.get('last_name', 'ASQ'), 'varchar')
        social_networks = funcs.cast(user_info.get('social_networks'), 'json')
        email_verified = funcs.cast(user_info.get('email_verified'), 'boolean')
        avatar_image_url = funcs.cast(user_info.get('picture'), 'varchar')
        account_state = funcs.cast(
            self._extracted_social_registration_payload.registration_payload.account_state,
            'accountstates',
        )
        # locale from the request has higher priority than locale from social network
        locale = funcs.cast(
            self._extracted_social_registration_payload.registration_payload.locale
            or social_network_locale_upper,
            'varchar',
        )
        social_network_name = funcs.cast(
            self._extracted_social_network.network.value, 'varchar'
        )
        allowed_to_set_space_booking_types = funcs.cast(
            True,
            # Uncomment to deny space booking type selection for the new vendors
            # self.has_user_event_permission(
            #     space_type_selector_enabled_timestamp
            # )
            # if space_type_selector_enabled_timestamp
            # else False,
            'boolean',
        )
        allowed_to_activate_spaces_without_sync = funcs.cast(
            True,
            # Uncomment to deny space activation without calendar sync for the new vendors
            # self.has_user_event_permission(space_calendar_sync_timestamp)
            # if space_calendar_sync_timestamp
            # else False,
            'boolean',
        )
        allowed_to_cancel_paid_bookings_as_vendor = funcs.cast(
            self.has_user_event_permission(
                paid_bookings_cancellation_timestamp
            )
            if paid_bookings_cancellation_timestamp
            else False,
            'boolean',
        )

        return {
            'account_state': account_state,
            'allowed_to_activate_spaces_without_sync': allowed_to_activate_spaces_without_sync,
            'allowed_to_cancel_paid_bookings_as_vendor': allowed_to_cancel_paid_bookings_as_vendor,
            'allowed_to_set_space_booking_types': allowed_to_set_space_booking_types,
            'avatar_image_url': avatar_image_url,
            'email': email,
            'email_verified': email_verified,
            'first_name': first_name,
            'last_name': last_name,
            'locale': locale,
            'social_network_name': social_network_name,
            'social_networks': social_networks,
        }
