"""
backend.apps.account.views
"""

from backend.apps.account.resources.access_token_refreshing import (
    AccessTokenRefreshing,
)
from backend.apps.account.resources.access_token_retrieving import (
    AccessTokenRetrieving,
)
from backend.apps.account.resources.account_retrieving import AccountRetrieving
from backend.apps.account.resources.account_updating import AccountUpdating
from backend.apps.account.resources.auth_token_deleting import (
    AuthTokenDeleting,
)
from backend.apps.account.resources.auth_token_retrieving import (
    AuthTokenRetrieving,
)
from backend.apps.account.resources.email_verifying import EmailVerifying
from backend.apps.account.resources.facebook_user_data_deletion import (
    FacebookUserDataDeletion,
)
from backend.apps.account.resources.phone_verifying import PhoneVerifying
from backend.apps.account.resources.registering import Registering
from backend.apps.account.resources.social_auth_token_retrieving import (
    SocialAuthTokenRetrieving,
)
from backend.apps.account.resources.verification_resending import (
    VerificationResending,
)
from backend.utils.views import BaseViewSet


class AccountViewSet(
    BaseViewSet,
    AccessTokenRefreshing,
    AccessTokenRetrieving,
    AccountUpdating,
    AccountRetrieving,
    AuthTokenDeleting,
    AuthTokenRetrieving,
    FacebookUserDataDeletion,
    EmailVerifying,
    PhoneVerifying,
    Registering,
    SocialAuthTokenRetrieving,
    VerificationResending,
):
    """
    Views of Account
    """

    prefix_api_path = ''
