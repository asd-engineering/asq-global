"""
backend.apps.collection.stores.specific_collection
"""

from typing import Any, Dict

from buildpg import funcs, V

from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.collection.models import CollectionModel
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.organisation.extractors.protocols import (
    ExtractedOrganisationIdProtocol,
)
from backend.apps.slug.extractors.protocols import ExtractedSlugLevelsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificCollectionBySlug(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSlugLevelsProtocol |
    ExtractedLocaleProtocol -> (
        SpecificCollectionBySlug
    ) -> CollectionProtocol
    """

    SQL_FILE_PATH: str = 'apps/collection/queries/specific_collection.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_slug: ExtractedSlugLevelsProtocol

    async def output(self) -> CollectionProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            collection = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not collection:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_type=exceptions.ErrorTypes.GENERAL,
                    error_text=f'Collection with slug {self._extracted_slug.slug_fields.get("slug")} not found.',
                    error_meta={
                        'slug': self._extracted_slug.slug_fields.get('slug')
                    },
                )

            return CollectionProtocol(collection=CollectionModel(**collection))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(self._extracted_locale.locale.value, 'varchar')
        where_clause = funcs.AND(
            V('c.slug')
            == funcs.cast(
                self._extracted_slug.slug_fields.get('slug'), 'varchar'
            ),
            V('c.has_public_page').is_(V('true')),
        )

        return {
            'locale': locale,
            'where': where_clause,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._extracted_slug.slug_fields.get('slug'):
            raise exceptions.JsonBadRequest(
                error_meta={
                    'slug': self._extracted_slug.slug_fields.get('slug')
                },
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                error_text='Slug is not provided',
                entity=self.__class__.__name__,
            )


class SpecificCollectionByOrganisationId(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedOrganisationIdProtocol |
    ExtractedLocaleProtocol -> (
        SpecificCollectionById
    ) -> CollectionProtocol
    """

    SQL_FILE_PATH: str = 'apps/collection/queries/specific_collection.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_organisation_id: ExtractedOrganisationIdProtocol

    async def output(self) -> CollectionProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            collection = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return CollectionProtocol(
                collection=CollectionModel(**collection)
                if collection
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(self._extracted_locale.locale.value, 'varchar')
        where_clause = V('o.organisation_id') == funcs.cast(
            self._extracted_organisation_id.organisation_id, 'int'
        )

        return {
            'locale': locale,
            'where': where_clause,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._extracted_organisation_id.organisation_id:
            raise exceptions.JsonBadRequest(
                error_meta={
                    'organisation_id': self._extracted_organisation_id.organisation_id
                },
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                error_text='Organisation ID is not provided',
                entity=self.__class__.__name__,
            )


class SpecificUserOrganisationCollection(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedLocaleProtocol -> (
        SpecificUserOrganisationCollection
    ) -> CollectionProtocol
    """

    SQL_FILE_PATH: str = 'apps/collection/queries/specific_collection.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_locale: ExtractedLocaleProtocol

    async def output(self) -> CollectionProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            collection = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return CollectionProtocol(
                collection=CollectionModel(**collection)
                if collection
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        locale = funcs.cast(self._extracted_locale.locale.value, 'varchar')
        account = self._request.get('account')
        account_id = account.account_id
        where_clause = V('a.account_id') == funcs.cast(account_id, 'int')

        return {
            'locale': locale,
            'where': where_clause,
        }
