"""
backend.qc.commands
"""

import subprocess  # nosec

from backend.main import settings
from backend.main.settings import get_postgres_url


class Commands:
    """
    Helper class to call shell commands from inside the python code
    """

    _db_url_arg: str

    def __init__(
        self,
        db_user: str = None,
        db_password: str = None,
        db_name: str = None,
        db_host: str = '127.0.0.1',
        db_port: str = '5432',
    ) -> None:
        """
        Initialization
        """

        # Keep sslmode disabled here because it will always break on prd environments
        if all([db_user, db_password, db_name]):
            self._db_url_arg = (
                f' -e DATABASE_URL=postgres://{db_user}:'
                f'{db_password}@{db_host}:{db_port}/{db_name}?sslmode=disable'
            )
        else:
            self._db_url_arg = f' -e DATABASE_URL={get_postgres_url(settings)}'

        self.commands = {
            'db_up': f'make db_up{self._db_url_arg}',
            'db_setup': f'make db_setup{self._db_url_arg}',
            'db_setup_for_pytest': f'make db_setup_for_pytest{self._db_url_arg}',
            'db_mock': f'make db_mock{self._db_url_arg}',
            'db_reset': f'make db_reset{self._db_url_arg}',
            'db_truncate': f'make db_truncate{self._db_url_arg}',
            'db_restore': f'make db_ext_restore{self._db_url_arg}',
            'db_wait': 'make db_wait',
        }

        # Used for Unit Test to validate test db existence
        if db_name:
            self.commands[
                'db_exist'
            ] = f'make db_exist{self._db_url_arg} DATABASE={db_name}'

    def create_test_database(self) -> int:
        """
        Create test database using DBMate command
        """

        return subprocess.call(self.commands['db_up'], shell=True)  # nosec

    def create_test_database_tables(self) -> int:
        """
        Create test database tables using DBMate command
        """

        return subprocess.call(self.commands['db_setup'], shell=True)  # nosec

    def create_test_database_tables_for_pytest(self) -> int:
        """
        Create test database tables using DBMate command
        """

        return subprocess.call(
            self.commands['db_setup_for_pytest'], shell=True  # nosec
        )

    def populate_test_database_with_mocks(self) -> int:
        """
        Populate test database tables with mock records using DBMate command (for pytest only)
        """

        return subprocess.check_call(
            self.commands['db_mock'], shell=True  # nosec
        )

    def wait_test_database_readiness(self) -> int:
        """
        Wait until the database is ready for connections
        """

        return subprocess.check_call(
            self.commands['db_wait'], shell=True  # nosec
        )

    def check_if_database_exist(self) -> int:
        """
        Wait until the database is ready for connections
        """

        return subprocess.check_call(
            self.commands['db_exist'], shell=True  # nosec
        )

    def reset_database(self) -> int:
        """
        Wait until the database is ready for connections
        """

        return subprocess.check_call(
            self.commands['db_reset'], shell=True  # nosec
        )
