import sqlite3
import tempfile
import unittest
import os
import tempfile
from pathlib import Path
from src.jarvis.datatypes import DataTypeManager
class TestDataTypeManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.manager = DataTypeManager(self.db_path)
    def tearDown(self):
        self.manager.close()
        self.temp_dir.cleanup()
    def create_user_type(self):
        return self.manager.create_type(
            "User",
            {
                "username": "text",
                "age": "integer",
            },
            identifier="username",
        )
    # CREATE OBJECT
    def test_create_object(self):
        self.create_user_type()
        user = self.manager.create_object(
            "User",
            {"username": "Anthony", "age": 17},
        )
        self.assertIsNotNone(user["id"])
        self.assertEqual(user["username"], "Anthony")
        self.assertEqual(user["age"], 17)
    def test_create_object_rejects_duplicate_identifier(self):
        self.create_user_type()
        self.manager.create_object(
            "User",
            {"username": "Anthony", "age": 17},
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.manager.create_object(
                "User",
                {"username": "Anthony", "age": 18},
            )
    def test_create_object_rejects_unknown_fields(self):
        self.create_user_type()
        with self.assertRaises(ValueError):
            self.manager.create_object(
                "User",
                {"username": "Anthony", "email": "test@example.com"},
            )
    # GET OBJECT
    def test_get_object_by_identifier(self):
        self.create_user_type()
        self.manager.create_object(
            "User",
            {"username": "Anthony", "age": 17},
        )
        user = self.manager.get_object("User", "Anthony")
        self.assertIsNotNone(user)
        self.assertEqual(user["username"], "Anthony")
    def test_get_object_returns_none_when_missing(self):
        self.create_user_type()
        result = self.manager.get_object("User", "Unknown")
        self.assertIsNone(result)
    # GET OBJECTS
    def test_get_objects(self):
        self.create_user_type()
        self.manager.create_object(
            "User",
            {"username": "Anthony", "age": 17},
        )
        self.manager.create_object(
            "User",
            {"username": "Carlos", "age": 20},
        )
        users = self.manager.get_objects("User")
        self.assertEqual(len(users), 2)
        self.assertEqual(
            {user["username"] for user in users},
            {"Anthony", "Carlos"},
        )
    def test_get_objects_returns_empty_list(self):
        self.create_user_type()
        self.assertEqual(self.manager.get_objects("User"), [])
    # EDIT OBJECT
    def test_edit_object(self):
        self.create_user_type()
        self.manager.create_object(
            "User",
            {"username": "Anthony", "age": 17},
        )
        user = self.manager.edit_object(
            "User",
            "Anthony",
            {"age": 18},
        )
        self.assertEqual(user["age"], 18)
    def test_edit_object_rejects_identifier_changes(self):
        self.create_user_type()
        self.manager.create_object(
            "User",
            {"username": "Anthony", "age": 17},
        )
        with self.assertRaises(ValueError):
            self.manager.edit_object(
                "User",
                "Anthony",
                {"username": "NewName"},
            )
    def test_edit_object_rejects_missing_object(self):
        self.create_user_type()
        with self.assertRaises(ValueError):
            self.manager.edit_object(
                "User",
                "Unknown",
                {"age": 18},
            )
    # DELETE OBJECT
    def test_delete_object(self):
        self.create_user_type()
        self.manager.create_object(
            "User",
            {"username": "Anthony", "age": 17},
        )
        result = self.manager.delete_object("User", "Anthony")
        self.assertTrue(result)
        self.assertEqual(self.manager.get_objects("User"), [])
    def test_delete_object_returns_false_when_missing(self):
        self.create_user_type()
        result = self.manager.delete_object("User", "Unknown")
        self.assertFalse(result)
    # EDIT TYPE
    def test_edit_type_preserves_objects(self):
        self.create_user_type()
        self.manager.create_object(
            "User",
            {"username": "Anthony", "age": 17},
        )
        self.manager.edit_type(
            "User",
            {
                "username": "text",
                "age": "integer",
                "email": "text",
            },
            identifier="username",
        )
        user = self.manager.get_object("User", "Anthony")
        self.assertEqual(user["username"], "Anthony")
        self.assertEqual(user["age"], 17)
        self.assertIsNone(user["email"])
    def test_edit_type_applies_unique_identifier(self):
        self.create_user_type()

        self.manager.create_object(
            "User",
            {"username": "Anthony", "age": 17},
        )
        self.manager.create_object(
            "User",
            {"username": "Carlos", "age": 20},
        )
        self.manager.edit_type(
            "User",
            {
                "username": "text",
                "age": "integer",
            },
            identifier="age",
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.manager.create_object(
                "User",
                {"username": "Duplicate", "age": 17},
            )
    def test_edit_type_rejects_duplicate_identifier_values(self):
        self.manager.create_type(
            "User",
            {
                "username": "text",
                "email": "text",
            },
        )
        self.manager.create_object(
            "User",
            {"username": "Anthony", "email": "same@example.com"},
        )
        self.manager.create_object(
            "User",
            {"username": "Carlos", "email": "same@example.com"},
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.manager.edit_type(
                "User",
                {
                    "username": "text",
                    "email": "text",
                },
                identifier="email",
            )
        # La estructura anterior debe seguir disponible.
        metadata = self.manager.get_type("User")
        self.assertEqual(metadata["identifier"], "id")
        users = self.manager.get_objects("User")
        self.assertEqual(len(users), 2)
    # DELETE TYPE
    def test_delete_type(self):
        self.create_user_type()
        result = self.manager.delete_type("User")
        self.assertTrue(result)
        self.assertIsNone(self.manager.get_type("User"))
    def test_delete_type_removes_its_table(self):
        metadata = self.create_user_type()
        table_name = metadata["table_name"]
        self.manager.delete_type("User")
        connection = sqlite3.connect(self.db_path)
        try:
            result = connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table' AND name = ?
                """,
                (table_name,),
            ).fetchone()
            self.assertIsNone(result)
        finally:
            connection.close()
    # ACCOUNTS
    def test_get_account_id_by_name(self):
        account_id = self.manager.create_account("personal")
        result = self.manager.get_account_id_by_name("personal")
        self.assertEqual(result, account_id)
    def test_get_account_id_by_name_returns_none_when_missing(self):
        result = self.manager.get_account_id_by_name("inexistente")
        self.assertIsNone(result)
    def test_get_account_id_by_name_strips_whitespace(self):
        account_id = self.manager.create_account("personal")
        result = self.manager.get_account_id_by_name("  personal  ")
        self.assertEqual(result, account_id)
    def test_get_account_id_by_name_rejects_empty_name(self):
        with self.assertRaises(ValueError):
            self.manager.get_account_id_by_name("   ")
    def test_get_account_id_by_name_rejects_non_string(self):
        with self.assertRaises(TypeError):
            self.manager.get_account_id_by_name(123)
    def test_get_account_id_by_name_distinguishes_accounts(self):
        personal_id = self.manager.create_account("personal")
        work_id = self.manager.create_account("trabajo")
        self.assertEqual(
            self.manager.get_account_id_by_name("personal"),
            personal_id,
        )
        self.assertEqual(
            self.manager.get_account_id_by_name("trabajo"),
            work_id,
        )
    def test_manager_uses_its_integration(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = DataTypeManager(
                db_path=os.path.join(temp_dir, "test.db"),
                integration="Redes",
            )
            try:
                created = manager.create_type(
                    "NeuralNetwork",
                    {"name": "text"},
                    identifier="name",
                )
                self.assertEqual(created["integration"], "Redes")
                stored = manager.get_type("NeuralNetwork")
                self.assertIsNotNone(stored)
                self.assertEqual(stored["integration"], "Redes")
                row = manager._ensure_open().execute(
                    """
                    SELECT account_id
                    FROM _jarvis_types
                    WHERE type_name = ?
                    """,
                    ("NeuralNetwork",),
                ).fetchone()
                self.assertEqual(row["account_id"], manager.account_id)
            finally:
                manager.close()
    def test_global_type_uses_account_zero(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = DataTypeManager(
                db_path=os.path.join(temp_dir, "global.db"),
                integration="core",
            )
            try:
                manager._create_global_type(
                    "InternalSettings",
                    {"name": "text"},
                    identifier="name",
                )
                row = manager._ensure_open().execute(
                    """
                    SELECT account_id
                    FROM _jarvis_types
                    WHERE type_name = ?
                    """,
                    ("InternalSettings",),
                ).fetchone()
                self.assertEqual(row["account_id"], 0)
            finally:
                manager.close()
if __name__ == "__main__":
    unittest.main()