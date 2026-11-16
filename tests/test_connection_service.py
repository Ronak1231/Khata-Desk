import os
import tempfile
import unittest
from unittest.mock import patch

from app.services.connection_service import (
    ConnectionConfigurationError,
    active_database_url,
    add_connection,
    delete_connection,
    list_connections,
    select_connection,
)


class ConnectionServiceTests(unittest.TestCase):
    def test_shared_postgres_profiles_are_encrypted_and_selectable(self):
        with tempfile.TemporaryDirectory() as data_dir:
            database_url = 'postgresql+psycopg://user:secret@db.example.com/books'
            with patch(
                'app.services.connection_service.test_database_connection',
                return_value=database_url,
            ):
                add_connection(data_dir, 'Main books', database_url)

            profiles = list_connections(data_dir)
            self.assertEqual(len(profiles), 1)
            profile = profiles[0]
            self.assertEqual(profile['name'], 'Main books')
            self.assertEqual(profile['host'], 'db.example.com')
            self.assertEqual(profile['database'], 'books')
            self.assertFalse(profile['is_active'])

            store_path = os.path.join(data_dir, 'connections.json')
            with open(store_path, encoding='utf-8') as store_file:
                saved = store_file.read()
            self.assertNotIn('secret', saved)
            self.assertNotIn(database_url, saved)

            select_connection(data_dir, profile['id'])
            self.assertEqual(active_database_url(data_dir), database_url)
            self.assertTrue(list_connections(data_dir)[0]['is_active'])

            delete_connection(data_dir, profile['id'])
            self.assertEqual(active_database_url(data_dir), None)
            self.assertEqual(list_connections(data_dir), [])

    def test_shared_sources_only_accept_postgresql(self):
        with self.assertRaises(ConnectionConfigurationError):
            from app.services.connection_service import _normalize_database_url
            _normalize_database_url('sqlite:///not-shared.db')


if __name__ == '__main__':
    unittest.main()
