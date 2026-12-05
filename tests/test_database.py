"""Database integration tests."""

import unittest
from contextlib import closing
from database import get_connection, DB_CONFIG


class DatabaseTests(unittest.TestCase):

    def test_database_connection(self):
        with closing(get_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT current_database(), current_user")
                database, user = cur.fetchone()
                self.assertEqual(database, DB_CONFIG["database"])
                self.assertTrue(user)

    def test_read_only_connection(self):
        with closing(get_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute("SHOW transaction_read_only")
                self.assertEqual(cur.fetchone()[0], "on")


if __name__ == "__main__":
    unittest.main()
