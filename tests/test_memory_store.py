import sqlite3
import tempfile
import unittest
from pathlib import Path
from src.jarvis.memory import MemoryStore
from src.jarvis.datatypes import DataTypeManager
from contextlib import closing
class TestMemoryStore(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.store = MemoryStore(self.db_path)
    def tearDown(self):
        self.store.close()
        self.temp_dir.cleanup()
    # REMEMBER / RECALL
    def test_remember_and_recall(self):
        self.store.remember("name", "JARVIS")
        self.assertEqual(self.store.recall("name"), "JARVIS")
    def test_remember_updates_existing_memory(self):
        self.store.remember("name", "JARVIS")
        self.store.remember("name", "JARVIS 2")
        self.assertEqual(self.store.recall("name"), "JARVIS 2")
        self.assertEqual(len(self.store.get_all()), 1)
    def test_recall_returns_none_when_missing(self):
        self.assertIsNone(self.store.recall("missing"))
    # FORGET
    def test_forget_existing_memory(self):
        self.store.remember("name", "JARVIS")
        self.assertTrue(self.store.forget("name"))
        self.assertIsNone(self.store.recall("name"))
    def test_forget_returns_false_when_missing(self):
        self.assertFalse(self.store.forget("missing"))
    # SEARCH / GET ALL / CLEAR
    def test_search_matches_key_and_value(self):
        self.store.remember("assistant", "JARVIS")
        self.store.remember("language", "Python")
        results = self.store.search("jarvis")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["key"], "assistant")
    def test_search_returns_empty_list_when_no_match(self):
        self.store.remember("assistant", "JARVIS")
        self.assertEqual(self.store.search("missing"), [])
    def test_get_all_returns_saved_memories(self):
        self.store.remember("assistant", "JARVIS")
        self.store.remember("language", "Python")
        results = self.store.get_all()
        self.assertEqual(len(results), 2)
        self.assertEqual(
            {row["key"] for row in results},
            {"assistant", "language"},
        )
    def test_clear_removes_all_memories(self):
        self.store.remember("assistant", "JARVIS")
        self.store.remember("language", "Python")
        self.store.clear()
        self.assertEqual(self.store.get_all(), [])
    # VALIDATION
    def test_remember_rejects_non_string_values(self):
        with self.assertRaises(TypeError):
            self.store.remember("key", 123)
    def test_remember_rejects_empty_values(self):
        with self.assertRaises(ValueError):
            self.store.remember("key", "   ")
        with self.assertRaises(ValueError):
            self.store.remember("   ", "value")
    def test_recall_rejects_non_string_key(self):
        with self.assertRaises(TypeError):
            self.store.recall(123)
    # LEGACY MIGRATION
    def test_migrates_legacy_memory_table(self):
        with closing(sqlite3.connect(self.db_path)) as connection:
            with connection:
                connection.execute("""
                    CREATE TABLE memory (
                        key TEXT NOT NULL,
                        value TEXT NOT NULL
                    )
                """)
                connection.execute(
                    "INSERT INTO memory (key, value) VALUES (?, ?)",
                    ("legacy_key", "legacy_value"),
                )
        self.store.close()
        self.store = MemoryStore(self.db_path)
        self.assertEqual(
            self.store.recall("legacy_key"),
            "legacy_value",
        )
    def test_migration_does_not_overwrite_existing_memory(self):
        self.store.remember("same_key", "current_value")
        with closing(sqlite3.connect(self.db_path)) as connection:
            with connection:
                connection.execute("""
                    CREATE TABLE memory (
                        key TEXT NOT NULL,
                        value TEXT NOT NULL
                    )
                """)
                connection.execute(
                    "INSERT INTO memory (key, value) VALUES (?, ?)",
                    ("same_key", "legacy_value"),
                )
        self.store.close()
        self.store = MemoryStore(self.db_path)
        self.assertEqual(
            self.store.recall("same_key"),
            "current_value",
        )
    def test_migration_preserves_legacy_table(self):
        with closing(sqlite3.connect(self.db_path)) as connection:
            with connection:
                connection.execute("""
                    CREATE TABLE memory (
                        key TEXT NOT NULL,
                        value TEXT NOT NULL
                    )
                """)
                connection.execute(
                    "INSERT INTO memory (key, value) VALUES (?, ?)",
                    ("legacy_key", "legacy_value"),
                )
        self.store.close()
        self.store = MemoryStore(self.db_path)
        with closing(sqlite3.connect(self.db_path)) as connection:
            with connection:
                table = connection.execute("""
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table' AND name = 'memory'
                """).fetchone()
        self.assertIsNotNone(table)
    def test_memories_are_isolated_between_accounts(self):
        with DataTypeManager(self.db_path) as manager:
            account_id = manager.create_account("personal")
        other_store = MemoryStore(
            self.db_path,
            account_id=account_id,
        )
        try:
            self.store.remember("name", "Cuenta predeterminada")
            other_store.remember("name", "Cuenta personal")
            self.assertEqual(
                self.store.recall("name"),
                "Cuenta predeterminada",
            )
            self.assertEqual(
                other_store.recall("name"),
                "Cuenta personal",
            )
        finally:
            other_store.close()
if __name__ == "__main__":
    unittest.main()