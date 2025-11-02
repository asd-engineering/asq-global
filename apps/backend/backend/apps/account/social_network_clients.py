"""
backend.apps.account.social_network_clients
"""

from aioauth_client import (
    FacebookClient,
    GoogleClient,
    LinkedinClient as BaseLinkedinClient,
)

from backend.apps.account.types import AuthFlow
from backend.main import settings


class LinkedinClient(BaseLinkedinClient):
    user_info_url = 'https://api.linkedin.com/v2/me'
    email_info_url = (
        'https://api.linkedin.com/v2/'
        'emailAddress?q=members&projection=(elements*(handle~))'
    )

    async def user_info_with_email(self):
        (user, info) = await self.user_info()
        data = await self.request('GET', self.email_info_url)
        user.email = data['elements'][0]['handle~']['emailAddress']
        info['email'] = user.email

        return user, info

    @staticmethod
    def user_parse(data):
        """
        Parse user data
        """
        yield 'id', data.get('id')
        yield 'email', data.get('emailAddress')
        yield 'first_name', data.get('localizedFirstName')
        yield 'last_name', data.get('localizedLastName')
        yield 'username', data.get('formattedName')
        yield 'picture', data.get('pictureUrl')
        yield 'link', data.get('publicProfileUrl')
        yield 'country', data.get('location', {}).get('name')


NETWORK_CLIENTS = {
    'facebook': {
        'client': FacebookClient(
            client_id=settings.FACEBOOK_APP_ID,
            client_secret=settings.FACEBOOK_APP_SECRET,
        ),
        'redirect_url_additional_parameters': {},
        'scope': 'email',
        'additional_kwargs': {'state': AuthFlow.LOGIN.value},
    },
    'google': {
        'client': GoogleClient(
            client_id=settings.GOOGLE_APP_ID,
            client_secret=settings.GOOGLE_APP_SECRET,
        ),
        'redirect_url_additional_parameters': {
            AuthFlow.LOGIN: '?authPopup=login',
            AuthFlow.SIGNUP: '?authPopup=sign-up',
        },
        'scope': 'email profile',
        'additional_kwargs': {},
    },
    'linkedin': {
        'client': LinkedinClient(
            client_id=settings.LINKEDIN_APP_ID,
            client_secret=settings.LINKEDIN_APP_SECRET,
        ),
        'redirect_url_additional_parameters': {},
        'scope': 'r_liteprofile r_emailaddress',
        'additional_kwargs': {
            'response_type': 'code',
        },
    },
}
