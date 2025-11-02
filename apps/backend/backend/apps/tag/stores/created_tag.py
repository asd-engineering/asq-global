"""
backend.apps.tag.stores.created_tag
"""

from typing import Any, Dict

from asyncpg import UniqueViolationError
from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.tag.models import TagModel
from backend.apps.tag.stores.protocols import TagsProtocol
from backend.apps.venue_tag.extractors.protocols import (
    ExtractedTagFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedTag(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedTagFieldsProtocol -> (
        CreatedTag
    ) -> TagsProtocol
    """

    SQL_FILE_PATH: str = 'apps/tag/queries/created_tag.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_tag_fields: ExtractedTagFieldsProtocol

    async def output(self) -> TagsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            created_tag = await self.run_query('fetchrow_b', **sql_values)
        except UniqueViolationError as exc:
            exc_dict = exc.as_dict()
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='already_exists',
                error_text='Tag already exists',
                error_meta={'message': exc_dict.get('detail')},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'tag_fields': self._extracted_tag_fields.tag_fields.model_dump(),
                },
            ) from exc
        else:
            return TagsProtocol(
                tags=[TagModel(**created_tag)] if created_tag else []
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        tag_importance = funcs.cast(
            self._extracted_tag_fields.tag_fields.tag_importance, 'int'
        )
        tag_name_nl = funcs.cast(
            self._extracted_tag_fields.tag_fields.tag_name_nl, 'varchar'
        )
        tag_name_en = funcs.cast(
            self._extracted_tag_fields.tag_fields.tag_name_en, 'varchar'
        )

        return {
            'tag_importance': tag_importance,
            'tag_name_en': tag_name_en,
            'tag_name_nl': tag_name_nl,
        }
