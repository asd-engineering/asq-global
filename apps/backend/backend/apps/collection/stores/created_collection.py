"""
backend.apps.collection.stores.created_collection
"""

from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.types import LocaleType
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionFieldsProtocol,
)
from backend.apps.collection.models import CollectionModel
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedCollection(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCollectionFieldsProtocol -> (
        CreatedCollection
    ) -> CollectionProtocol
    """

    SQL_FILE_PATH: str = 'apps/collection/queries/created_collection.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_collection_fields: ExtractedCollectionFieldsProtocol

    async def output(self) -> CollectionProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            collection = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._extracted_collection_fields.collection_fields,
                },
            ) from exc
        else:
            if not collection:
                raise exceptions.RecordCreatingError(
                    entity=self.__class__.__name__,
                    error_text='Collection was not created',
                    error_meta={
                        'fields': self._extracted_collection_fields.collection_fields,
                    },
                )
            return CollectionProtocol(collection=CollectionModel(**collection))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        fields = {
            'collection_name': funcs.cast(
                self._extracted_collection_fields.collection_fields.name,
                'varchar',
            ),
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
        }
        values = Values(**fields)

        account: AccountModel = self._request.get('account')
        organisation_id = funcs.cast(
            account.organisation_id if account else None, 'int'
        )
        locale = funcs.cast(LocaleType.NL.value, 'varchar')

        return {
            'locale': locale,
            'organisation_id': organisation_id,
            'values': values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        collection_id = (
            self._extracted_collection_fields.collection_fields.collection_id
        )
        if collection_id:
            raise exceptions.ConflictStateError(
                entity=self.__class__.__name__,
                error_text='Collection ID must be empty',
            )
