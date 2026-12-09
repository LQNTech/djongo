import os
import threading
from logging import getLogger
from pymongo import MongoClient

logger = getLogger(__name__)
# db name -> (pid of the process that created the client, MongoClient)
clients = {}
_clients_lock = threading.Lock()


def _reset_lock_after_fork():
    # The parent may have been inside connect() when it forked; the child
    # would inherit the lock held and block forever.
    global _clients_lock
    _clients_lock = threading.Lock()


if hasattr(os, 'register_at_fork'):
    os.register_at_fork(after_in_child=_reset_lock_after_fork)


def connect(db, **kwargs):
    """
    Return the MongoClient shared by every Django connection to `db` in
    this process.

    MongoClient is thread-safe and keeps its own connection pool, so one
    instance per database lives for the whole process. Django connections
    must not close it: other threads may be using it, and since PyMongo 4
    a closed MongoClient cannot be used again.

    A MongoClient is not fork-safe before PyMongo 4.3 (a child can inherit
    its locks held), so a forked process (gunicorn or Celery worker) gets
    a new one. The parent's client is left alone: closing it from the
    child could send commands over sockets the parent is still using.
    """
    pid = os.getpid()
    with _clients_lock:
        cached = clients.get(db)
        if cached is not None and cached[0] == pid:
            return cached[1]
        if cached is None:
            logger.debug('New MongoClient connection')
        else:
            logger.debug('New MongoClient connection after fork')
        client = MongoClient(**kwargs, connect=False)
        clients[db] = (pid, client)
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
