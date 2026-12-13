from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from . import config


@contextmanager
def transaction():
    # Уровень изоляции по умолчанию - READ COMMITTED.
    # Выход без исключения = COMMIT, с исключением = ROLLBACK.
    with psycopg.connect(config.database_url(), row_factory=dict_row) as conn:
        yield conn
