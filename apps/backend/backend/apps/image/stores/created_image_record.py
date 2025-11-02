"""
backend.apps.image.stores.created_image_record
"""

from typing import Any, Dict, Optional

from asyncpg import NoDataFoundError
from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.image.models import ImageModel
from backend.apps.image.stores.protocols import ImageProtocol
from backend.apps.image.stores.protocols import UploadedImageProtocol
from backend.apps.image.types import ImageEntityTypes
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedImageRecord(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    UploadedImageProtocol -> ( CreatedImageRecord ) -> ImageProtocol
    """

    SQL_FILE_PATH: str = 'apps/image/queries/created_image.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _uploaded_image: UploadedImageProtocol

    async def output(self) -> ImageProtocol:
        """
        Producing strongly typed output for other step-components
        """

        image_entity_type = self._uploaded_image.upload_meta.pop(
            'entity_type', None
        )

        # if the uploaded image is a user avatar, first check if the user already has an avatar
        # if so, delete the old avatar first
        user: AccountModel = self._request['account']
        if (
            user.avatar_image
            and image_entity_type == ImageEntityTypes.ACCOUNT.value
        ):
            self.SQL_FILE_PATH: str = (
                'apps/image/queries/bulk_deleted_images.sql'
            )
            try:
                sql_values = {
                    'entity_id': funcs.cast(user.account_id, 'int'),
                    'entity_type': funcs.cast(
                        image_entity_type, 'imageentitytypes'
                    ),
                    'where': funcs.cast(True, 'boolean'),
                }
                await self.run_query('execute_b', **sql_values)
            except Exception as exc:
                logger.warning(f'Failed to delete old avatar image: {exc}')
                pass
            finally:
                self.SQL_FILE_PATH: str = (
                    'apps/image/queries/created_image.sql'
                )

        sql_values = self._prepare_sql_values(image_entity_type)

        try:
            image = await self.run_query('fetchrow_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ImageProtocol(image=ImageModel(**image))

    def _prepare_sql_values(
        self, image_entity_type: Optional[ImageEntityTypes]
    ) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        entity_id = self._uploaded_image.upload_meta.pop('entity_id', None)
        image_url = self._uploaded_image.upload_meta.get('url')

        return {
            'entity_id': funcs.cast(entity_id, 'int'),
            'entity_type': funcs.cast(image_entity_type, 'imageentitytypes'),
            'image_url': funcs.cast(image_url, 'varchar'),
        }
