import unittest
from src.jarvis.brain import (
    _AI_CORE,
    get_integrations,
    register_integration,
    unregister_integration,
)
from unittest.mock import patch
from jarvis import brain
from jarvis.ai.structures import AnalysisResult
from src.jarvis.ai.structures import ActionPlan,Action
class TestBrainIntegrations(unittest.TestCase):
    def setUp(self):
        self.name = "test_custom_integration"
        unregister_integration(self.name)
    def tearDown(self):
        unregister_integration(self.name)
    def test_register_integration(self):
        handler = lambda parameters: "Integración ejecutada."
        register_integration(self.name, handler)
        self.assertIs(get_integrations()[self.name], handler)
    def test_registered_integration_can_be_executed(self):
        register_integration(
            self.name,
            lambda parameters: f"Hola, {parameters['name']}.",
        )
        plan = ActionPlan(
            actions=[
                Action(
                    name=self.name,
                    parameters={"name": "JARVIS"},
                )
            ],
            requires_confirmation=False,
        )
        result = _AI_CORE.execute_plan(plan)
        self.assertTrue(result.success)
        self.assertEqual(result.output, "Hola, JARVIS.")
    def test_duplicate_integration_is_rejected(self):
        register_integration(self.name, lambda parameters: "Primera.")
        with self.assertRaises(ValueError):
            register_integration(
                self.name,
                lambda parameters: "Segunda.",
            )
    def test_integration_can_be_replaced(self):
        register_integration(self.name, lambda parameters: "Primera.")
        replacement = lambda parameters: "Segunda."
        register_integration(
            self.name,
            replacement,
            replace=True,
        )
        self.assertIs(get_integrations()[self.name], replacement)
    def test_unregister_integration(self):
        register_integration(self.name, lambda parameters: "Listo.")
        self.assertTrue(unregister_integration(self.name))
        self.assertNotIn(self.name, get_integrations())
    def test_unregister_missing_integration(self):
        self.assertFalse(unregister_integration(self.name))
    def test_invalid_integration_name(self):
        with self.assertRaises(ValueError):
            register_integration("  ", lambda parameters: "")
    def test_invalid_integration_handler(self):
        with self.assertRaises(TypeError):
            register_integration(self.name, "not callable")
    def test_get_integrations_returns_copy(self):
        register_integration(self.name, lambda parameters: "Listo.")
        integrations = get_integrations()
        integrations.clear()
        self.assertIn(self.name, get_integrations())
class TestBrainClear(unittest.TestCase):
    @patch("jarvis.brain.os.system")
    def test_clear_clears_terminal(self, mock_system):
        result = brain._clear()
        mock_system.assert_called_once_with(
            "cls" if brain.os.name == "nt" else "clear"
        )
        self.assertEqual(result, "Terminal limpiada.")
    def test_clear_does_not_require_confirmation(self):
        result = AnalysisResult(
            intent="clear",
            confidence=1.0,
            understood=True,
        )
        self.assertFalse(
            brain._requires_confirmation(result)
        )
class TestBrainAccountCommands(unittest.TestCase):
    @patch("jarvis.brain.DataTypeManager")
    def test_create_account(self, mock_manager):
        manager = mock_manager.return_value.__enter__.return_value
        manager.create_account.return_value = 5
        result = brain._handle_account_command(
            "crear cuenta Personal"
        )
        manager.create_account.assert_called_once_with("Personal")
        self.assertEqual(result, "Cuenta 'Personal' creada con ID 5.")
    @patch("jarvis.brain.DataTypeManager")
    def test_rename_account(self, mock_manager):
        manager = mock_manager.return_value.__enter__.return_value
        result = brain._handle_account_command(
            "renombrar cuenta 2 Trabajo"
        )
        manager.rename_account.assert_called_once_with(2, "Trabajo")
        self.assertEqual(result, "Cuenta 2 renombrada a 'Trabajo'.")
    @patch("jarvis.brain.DataTypeManager")
    def test_set_default_account(self, mock_manager):
        manager = mock_manager.return_value.__enter__.return_value
        result = brain._handle_account_command(
            "cuenta predeterminada 2"
        )
        manager.set_default_account.assert_called_once_with(2)
        self.assertEqual(
            result,
            "La cuenta 2 es ahora la predeterminada."
        )
    def test_invalid_rename_format(self):
        result = brain._handle_account_command(
            "renombrar cuenta dos Trabajo"
        )
        self.assertEqual(
            result,
            "Formato: renombrar cuenta <ID> <nombre>"
        )
    def test_unrelated_command_returns_none(self):
        self.assertIsNone(
            brain._handle_account_command("hola JARVIS")
        )
if __name__ == "__main__":
    unittest.main()