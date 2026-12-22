import tempfile
import unittest
from pathlib import Path

from news_agent.storage import get_briefing, list_briefings, save_briefing


class BriefingStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.archive_dir = Path(self.temp_dir.name) / "saved_briefings"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_briefings_are_separated_by_user(self):
        alice_entry = save_briefing(
            "# Alice briefing",
            topic="AI",
            archive_dir=self.archive_dir,
            username="Alice",
        )
        bob_entry = save_briefing(
            "# Bob briefing",
            topic="Markets",
            archive_dir=self.archive_dir,
            username="Bob",
        )

        alice_items = list_briefings(
            archive_dir=self.archive_dir,
            username="alice",
        )
        bob_items = list_briefings(
            archive_dir=self.archive_dir,
            username="bob",
        )

        self.assertEqual([item["id"] for item in alice_items], [alice_entry["id"]])
        self.assertEqual([item["id"] for item in bob_items], [bob_entry["id"]])

    def test_user_cannot_get_another_users_briefing(self):
        entry = save_briefing(
            "# Private briefing",
            topic="Security",
            archive_dir=self.archive_dir,
            username="Alice",
        )

        found, text = get_briefing(
            entry["id"],
            archive_dir=self.archive_dir,
            username="Bob",
        )

        self.assertIsNone(found)
        self.assertIsNone(text)

    def test_owner_can_retrieve_saved_briefing(self):
        entry = save_briefing(
            "# Private briefing",
            topic="Security",
            archive_dir=self.archive_dir,
            username="Alice",
        )

        found, text = get_briefing(
            entry["id"],
            archive_dir=self.archive_dir,
            username="Alice",
        )

        self.assertEqual(found["username"], "Alice")
        self.assertEqual(text, "# Private briefing")


if __name__ == "__main__":
    unittest.main()
