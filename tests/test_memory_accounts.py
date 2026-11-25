import tempfile
import unittest
from pathlib import Path
from src.jarvis.datatypes import DataTypeManager
from src.jarvis.memory import MemoryStore
class TestMemoryAccounts(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "accounts.db"
        with DataTypeManager(self.db_path) as manager:
            self.personal_id = manager.create_account("Personal")
            self.work_id = manager.create_account("Trabajo")
    def tearDown(self):
        self.temp_dir.cleanup()
    def test_accounts_have_separate_memories(self):
        with MemoryStore(
            self.db_path, self.personal_id
        ) as personal:
            personal.remember("nombre", "Anthony")
        with MemoryStore(
            self.db_path, self.work_id
        ) as work:
            work.remember("nombre", "JARVIS")
        with MemoryStore(
            self.db_path, self.personal_id
        ) as personal:
            self.assertEqual(personal.recall("nombre"), "Anthony")
        with MemoryStore(
            self.db_path, self.work_id
        ) as work:
            self.assertEqual(work.recall("nombre"), "JARVIS")
    def test_invalid_account_is_rejected(self):
        with self.assertRaises(ValueError):
            MemoryStore(self.db_path, 9999)
if __name__ == "__main__":
    unittest.main()