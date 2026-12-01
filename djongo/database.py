import threading
from logging import getLogger
from pymongo import MongoClient

logger = getLogger(__name__)
clients = {}
_clients_lock = threading.Lock()


def connect(db, **kwargs):
    """
    Return the MongoClient shared by every Django connection to `db`.

    MongoClient is thread-safe and keeps its own connection pool, so one
    instance per database lives for the whole process. Django connections
    must not close it: other threads may be using it, and since PyMongo 4
    a closed MongoClient cannot be used again.
    """
    with _clients_lock:
        try:
            return clients[db]
        except KeyError:
            logger.debug('New MongoClient connection')
            client = clients[db] = MongoClient(**kwargs, connect=False)
            return client


class Error(Exception):  # NOQA: StandardError undefined on PY3
    pass


class InterfaceError(Error):
    pass


class DatabaseError(Error):
    pass


class DataError(DatabaseError):
    pass


class OperationalError(DatabaseError):
    pass


class IntegrityError(DatabaseError):
    pass


class InternalError(DatabaseError):
    pass


class ProgrammingError(DatabaseError):
    pass


class NotSupportedError(DatabaseError):
    pass


def Binary(value):
    return value
