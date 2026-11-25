import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from src.jarvis import memory
class MemoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.database_path = self.root / "new_data" / "jarvis.db"
        self.legacy_path = self.root / "old_data" / "jarvis.db"
        self.legacy_path.parent.mkdir(parents=True)
        with closing(sqlite3.connect(self.legacy_path)) as connection:
            with connection:
                connection.execute("""
                    CREATE TABLE memory (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        key TEXT UNIQUE NOT NULL,
                        value TEXT NOT NULL
                    )
                """)
                connection.execute(
                    "INSERT INTO memory (key, value) VALUES (?, ?)",
                    ("nombre", "JARVIS")
                )
        self.legacy_patch = patch.object(
            memory, "LEGACY_DATABASE_PATH", self.legacy_path
        )
        self.legacy_patch.start()
        self.store = None
    def tearDown(self):
        if self.store is not None:
            self.store.close()
        self.legacy_patch.stop()
        self.temp_dir.cleanup()
    def test_migration_preserves_memory(self):
        self.store = memory.MemoryStore(self.database_path)
        self.assertEqual(
            self.store.recall("nombre"),
            "JARVIS"
        )
    def test_legacy_database_is_preserved(self):
        self.store = memory.MemoryStore(self.database_path)
        self.assertTrue(self.legacy_path.exists())
    def test_existing_database_is_not_overwritten(self):
        self.database_path.parent.mkdir(parents=True)
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                connection.execute("""
                    CREATE TABLE memory (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        key TEXT UNIQUE NOT NULL,
                        value TEXT NOT NULL
                    )
                """)
                connection.execute(
                    "INSERT INTO memory (key, value) VALUES (?, ?)",
                    ("nombre", "JARVIS NUEVO")
                )
        self.store = memory.MemoryStore(self.database_path)
        self.assertEqual(
            self.store.recall("nombre"),
            "JARVIS NUEVO"
        )
if __name__ == "__main__":
    unittest.main()