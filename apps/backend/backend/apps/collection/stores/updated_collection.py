"""
backend.apps.collection.stores.updated_collection
"""

from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.account.types import LocaleType
from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionFieldsProtocol,
)
from backend.apps.collection.models import CollectionModel
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedCollection(Flowable, SQLReadingMixin, CacheMixin):
    """
    DBConnectedProtocol |
    ExtractedCollectionFieldsProtocol -> (
        UpdatedCollection
    ) -> CollectionProtocol
    """

    SQL_FILE_PATH: str = 'apps/collection/queries/updated_collection.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_collection_fields: ExtractedCollectionFieldsProtocol

    async def output(self) -> CollectionProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            collection = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'collection_id': self._extracted_collection_fields.collection_fields.collection_id,
                    'fields': self._extracted_collection_fields.collection_fields,
                },
            ) from exc
        else:
            if collection and collection.get('slug'):
                slug = collection.get('slug')
                cache = self._request.app['redis']
                await self.invalidate_cache(
                    cache=cache, key_pattern=f'get_collection*{slug}*'
                )

            return CollectionProtocol(
                collection=CollectionModel(**collection)
                if collection
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        collection_id = funcs.cast(
            self._extracted_collection_fields.collection_fields.collection_id,
            'int',
        )
        locale = funcs.cast(LocaleType.NL.value, 'varchar')
        fields = {
            'about_us': funcs.cast(
                self._extracted_collection_fields.collection_fields.about_us,
                'text',
            ),
            'promo_text': funcs.cast(
                self._extracted_collection_fields.collection_fields.promo_text,
                'text',
            ),
            'website': funcs.cast(
                self._extracted_collection_fields.collection_fields.website,
                'varchar',
            ),
            'has_public_page': funcs.cast(
                self._extracted_collection_fields.collection_fields.has_public_page,
                'boolean',
            ),
            'collection_name': funcs.cast(
                self._extracted_collection_fields.collection_fields.name,
                'varchar',
            ),
        }
        values = Values(**fields)

        return {
            'collection_id': collection_id,
            'locale': locale,
            'values': values,
        }
