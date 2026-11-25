import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.jarvis import memory
from src.jarvis.brain import process_command
from src.jarvis import brain
from src.jarvis.platform import get_system_info
from src.jarvis.capabilities import get_capabilities
class JarvisCoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        temp_path = Path(self.temp_dir.name)
        self.database_patch = patch.object(
            memory,
            "DATABASE_PATH",
            temp_path / "test.db",
        )
        self.database_patch.start()
        brain._PENDING_GROUP_SELECTION = None
        brain._PENDING_PLAN = None
        brain._PENDING_ACTION_INDEX = 0
        brain._PENDING_OPERATION = None
        brain._PENDING_INTEGRATION = None
    def tearDown(self):
        self.database_patch.stop()
        self.temp_dir.cleanup()
        brain._PENDING_GROUP_SELECTION = None
        brain._PENDING_PLAN = None
        brain._PENDING_ACTION_INDEX = 0
        brain._PENDING_OPERATION = None
        brain._PENDING_INTEGRATION = None
    def test_save_and_get_memory(self):
        with memory.MemoryStore(memory.DATABASE_PATH) as store:
            store.remember("nombre", "JARVIS")
            self.assertEqual(store.recall("nombre"), "JARVIS")
    def test_update_memory(self):
        with memory.MemoryStore(memory.DATABASE_PATH) as store:
            store.remember("nombre", "JARVIS")
            store.remember("nombre", "JARVIS 2")
            self.assertEqual(store.recall("nombre"), "JARVIS 2")
    def test_missing_memory(self):
        with memory.MemoryStore(memory.DATABASE_PATH) as store:
            self.assertIsNone(store.recall("inexistente"))
    def test_delete_memory(self):
        with memory.MemoryStore(memory.DATABASE_PATH) as store:
            store.remember("nombre", "JARVIS")
            store.forget("nombre")
            self.assertIsNone(store.recall("nombre"))
    def test_empty_memory_values(self):
        with memory.MemoryStore(memory.DATABASE_PATH) as store:
            with self.assertRaises(ValueError):
                store.remember("nombre", " ")
    def test_remember_command(self):
        response = process_command("recuerda nombre: JARVIS")
        self.assertIn("PLAN DE EJECUCIÓN", response)
        response = process_command("S")
        self.assertIn("¿A qué grupo", response)
        with patch.object(
            brain._BACKGROUND_TASKS,
            "submit_task",
            side_effect=lambda task, *args, **kwargs: (
                task(),
                "task-1",
            )[1],
        ):
            response = process_command("1")
        self.assertIn("1 acción(es) enviada(s)", response)
        with memory.MemoryStore(memory.DATABASE_PATH) as store:
            self.assertEqual(store.recall("nombre"), "JARVIS")
    def test_retrieve_command(self):
        with memory.MemoryStore(memory.DATABASE_PATH) as store:
            store.remember("nombre", "JARVIS")
        self.assertEqual(
            process_command("recupera nombre"),
            "JARVIS",
        )
    def test_empty_command(self):
        self.assertEqual(
            process_command(""),
            "No he recibido ninguna instrucción.",
        )
    def test_help_command(self):
        self.assertIn(
            "Comandos disponibles",
            process_command("ayuda"),
        )
    def test_system_detection(self):
        info = get_system_info()
        self.assertIn("system", info)
        self.assertIn("architecture", info)
        self.assertGreaterEqual(info["cpu_cores"], 1)
    def test_capabilities(self):
        capabilities = get_capabilities()
        self.assertTrue(capabilities["system_detection"])
        self.assertTrue(capabilities["persistent_memory"])
        self.assertTrue(capabilities["command_processing"])
if __name__ == "__main__":
    unittest.main()