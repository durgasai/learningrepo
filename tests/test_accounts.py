import sqlite3
import tempfile
import unittest
from pathlib import Path

from news_agent.accounts import authenticate, create_account, initialize_accounts_database


class AccountDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "accounts.db"
        initialize_accounts_database(self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_and_authenticate_account(self):
        created, message = create_account("sample_user", "user@example.com", "secure-pass")

        self.assertTrue(created, message)
        account = authenticate("SAMPLE_USER", "secure-pass")
        self.assertIsNotNone(account)
        self.assertEqual(account["username"], "sample_user")

    def test_wrong_password_is_rejected(self):
        create_account("sample_user", "user@example.com", "secure-pass")

        self.assertIsNone(authenticate("sample_user", "wrong-pass"))

    def test_duplicate_username_is_rejected(self):
        create_account("sample_user", "one@example.com", "secure-pass")

        created, message = create_account("sample_user", "two@example.com", "another-pass")
        self.assertFalse(created)
        self.assertIn("already registered", message)

    def test_password_is_not_stored_as_plaintext(self):
        create_account("sample_user", "user@example.com", "secure-pass")

        with sqlite3.connect(self.database_path) as connection:
            stored = connection.execute(
                "SELECT password_hash, password_salt FROM accounts"
            ).fetchone()
        self.assertNotEqual(stored[0], "secure-pass")
        self.assertTrue(stored[0])
        self.assertTrue(stored[1])


if __name__ == "__main__":
    unittest.main()
