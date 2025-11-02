"""
backend.apps.social_media.stores.all_social_media
"""

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.social_media.models import SocialMediaModel
from backend.apps.social_media.stores.protocols import AllSocialMediaProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllSocialMedia(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        AllSocialMedia
    ) -> AllSocialMediaProtocol
    """

    SQL_FILE_PATH: str = 'apps/social_media/queries/all_social_media.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> AllSocialMediaProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            social_media = await self.run_query('fetch_b', **{})
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return AllSocialMediaProtocol(
                social_media=[
                    SocialMediaModel(**media) for media in social_media
                ]
            )
