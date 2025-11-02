"""
backend.apps.database.resources.query_mixin
"""

from pathlib import Path
from functools import lru_cache
from typing import Any, Dict

from backend.utils import exceptions


@lru_cache(maxsize=128, typed=True)  # typed will cache as per different arg.
def query_cached(sql_file_path):
    """
    Read SQL from the file, cache the file and return it as a string.
    """

    path = Path(__file__).parents[3] / sql_file_path

    if not (path.exists() and path.is_file()):
        raise exceptions.SQLLoadingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity='sql',
            error_meta={'path': path},
            error_text='SQL file does not exist',
        )

    with path.open() as sql_file:
        return sql_file.read()


class SQLReadingMixin:
    """
    Mixin for classes that reads SQL from the *.sql file
    """

    SQL_FILE_PATH: str

    @property
    def _query(self):
        """
        Read SQL from cache or read SQL from file and return as a string.
        """

        return query_cached(self.SQL_FILE_PATH)

    async def run_query(
        self, method: str, **sql_values: Dict[str, Any]
    ) -> Any:
        """
        Execute the query using the SQL_FILE_PATH and connection from the input protocol of the Flowable
        """

        if not self.SQL_FILE_PATH:
            raise exceptions.SQLLoadingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text='SQL_FILE_PATH is not defined',
            )

        if method not in ('fetchrow_b', 'fetch_b', 'fetchval_b', 'execute_b'):
            raise exceptions.SQLLoadingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=(
                    f'Query method {method} is not a valid method. '
                    f'Valid methods are: fetchrow_b, fetch_b, fetchval_b, execute_b'
                ),
            )

        if not hasattr(self, '_db_connected'):
            raise exceptions.SQLLoadingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text='Missing DBConnectedProtocol input',
            )

        connection_input = getattr(self, '_db_connected')  # noqa: B009
        if not hasattr(connection_input, 'connection'):
            raise exceptions.SQLLoadingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text='Database connection is not available',
            )

        conn = connection_input.connection  # noqa: B009

        return await getattr(conn, method)(self._query, **sql_values)


class GQLReadingMixin:
    """
    Mixin for classes that reads GraphQL queries/mutations from the *.gql file
    """

    GQL_FILE_PATH: str

    _gql: str  # cache of

    def _read_gql(self) -> str:
        """
        Reads GQL (Graph Query Language) content from the file and return it
        as a string
        """
        if not hasattr(self, '_gql'):
            path = Path(__file__).parents[3] / self.GQL_FILE_PATH

            if not (path.exists() and path.is_file()):
                raise exceptions.GQLLoadingError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity='gql',
                    error_meta={'path': path},
                    error_text='GQL file does not exist',
                )

            with path.open() as gql_file:
                self._gql = gql_file.read()

        return self._gql
