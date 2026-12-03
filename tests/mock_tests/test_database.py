from unittest import TestCase
from unittest.mock import MagicMock, patch

from djongo import database
from djongo.base import DatabaseWrapper, _uuid_representation_configured


class TestConnect(TestCase):

    def setUp(self):
        database.clients.clear()
        patcher = patch('djongo.database.MongoClient',
                        side_effect=lambda **kwargs: MagicMock(name='MongoClient'))
        self.mongo_client = patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(database.clients.clear)

    def test_same_process_reuses_client(self):
        with patch('djongo.database.os.getpid', return_value=100):
            first = database.connect(db='db1', host='mongodb://h')
            second = database.connect(db='db1', host='mongodb://h')
        self.assertIs(first, second)
        self.mongo_client.assert_called_once_with(host='mongodb://h', connect=False)

    def test_one_client_per_database(self):
        with patch('djongo.database.os.getpid', return_value=100):
            first = database.connect(db='db1')
            second = database.connect(db='db2')
        self.assertIsNot(first, second)
        self.assertEqual(self.mongo_client.call_count, 2)

    def test_forked_process_gets_new_client(self):
        with patch('djongo.database.os.getpid', return_value=100):
            parent = database.connect(db='db1', host='mongodb://h')
        with patch('djongo.database.os.getpid', return_value=200):
            child = database.connect(db='db1', host='mongodb://h')
            child_again = database.connect(db='db1', host='mongodb://h')
        self.assertIsNot(parent, child)
        self.assertIs(child, child_again)
        self.assertEqual(self.mongo_client.call_count, 2)
        # The parent's client is not touched from the child.
        parent.close.assert_not_called()

    def test_lock_is_replaced_after_fork(self):
        old_lock = database._clients_lock
        old_lock.acquire()
        try:
            database._reset_lock_after_fork()
            self.assertIsNot(database._clients_lock, old_lock)
            self.assertFalse(database._clients_lock.locked())
        finally:
            old_lock.release()


class TestClose(TestCase):

    def test_close_keeps_shared_client_open(self):
        wrapper = DatabaseWrapper({
            'ENGINE': 'djongo', 'NAME': 'db1',
            'TIME_ZONE': None, 'CONN_MAX_AGE': 0, 'CONN_HEALTH_CHECKS': False,
            'OPTIONS': {}, 'AUTOCOMMIT': True, 'ATOMIC_REQUESTS': False,
        })
        wrapper.connection = MagicMock(name='Database')
        wrapper._close()
        wrapper.connection.client.close.assert_not_called()


class TestUuidRepresentationConfigured(TestCase):

    def test_not_configured(self):
        self.assertFalse(_uuid_representation_configured({}))
        self.assertFalse(_uuid_representation_configured({'host': 'mongodb://h/db?authSource=admin'}))
        self.assertFalse(_uuid_representation_configured({'host': ['mongodb://a', 'mongodb://b']}))

    def test_keyword(self):
        self.assertTrue(_uuid_representation_configured({'uuidRepresentation': 'standard'}))
        self.assertTrue(_uuid_representation_configured({'uuidrepresentation': 'standard'}))

    def test_connection_string(self):
        self.assertTrue(_uuid_representation_configured(
            {'host': 'mongodb+srv://u:p@c/db?authSource=admin&uuidRepresentation=standard'}))
        self.assertTrue(_uuid_representation_configured(
            {'host': ['mongodb://a/?uuidrepresentation=standard']}))
