"""
backend.apps.database.pool
"""

from typing import Optional

from asyncpg.pool import Pool


pool: Optional[Pool] = None
