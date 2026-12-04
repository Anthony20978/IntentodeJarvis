import unittest
from unittest.mock import patch
import copy
from . import dev
# =========================================================
# Administrador de datos simulado
# =========================================================
class FakeDataTypeManager:
    types = {}
    objects = {}
    def __init__(self, *args, **kwargs):
        pass
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return None
    def create_type(self, name, fields, integration=None, identifier=None):
        self.types[name] = {
            "fields": fields,
            "integration": integration,
            "identifier": identifier
        }
    def create_object(self, type_name, data, integration=None):
        key = (type_name, data["name"])
        if key in self.objects:
            raise ValueError("El objeto ya existe.")
        self.objects[key] = copy.deepcopy(data)
        return True
    def get_object(self, type_name, identifier, integration=None):
        obj = self.objects.get((type_name, identifier))
        return copy.deepcopy(obj) if obj is not None else None
    def get_objects(self, type_name, integration=None):
        return [
            copy.deepcopy(value)
            for (kind, _), value in self.objects.items()
            if kind == type_name
        ]
    def edit_object(self, type_name, identifier, changes, integration=None):
        key = (type_name, identifier)
        if key not in self.objects:
            raise ValueError("El objeto no existe.")
        self.objects[key].update(copy.deepcopy(changes))
        return True
    def delete_object(self, type_name, identifier, integration=None):
        key = (type_name, identifier)
        if key not in self.objects:
            raise ValueError("El objeto no existe.")
        del self.objects[key]
        return True
# =========================================================
# Configuración general
# =========================================================
class NeuralTestCase(unittest.TestCase):
    def setUp(self):
        FakeDataTypeManager.types = {}
        FakeDataTypeManager.objects = {}
        self.manager_patch = patch.object(
            dev,
            "DataTypeManager",
            FakeDataTypeManager
        )
        self.manager_patch.start()
    def tearDown(self):
        self.manager_patch.stop()
    def create_network(self, name="red_test"):
        with dev.neural_integration() as nn:
            nn.create_network(
                name=name,
                activation="relu",
                layers=2,
                enters=2,
                results=1,
                layers_sizes=[3, 2]
            )
    def create_training(self, name="datos_test"):
        with dev.neural_integration() as nn:
            nn.create_training_list(
                name=name,
                enters=[[0, 0], [1, 1]],
                results=[[0], [1]]
            )
# =========================================================
# Pruebas de las clases
# =========================================================
class TestNeuralClasses(NeuralTestCase):
    def test_create_neural(self):
        red = dev.neural(
            name="red",
            activation=dev.Activation.Relu,
            layers=2,
            enters=2,
            results=1
        )
        self.assertEqual(red.name, "red")
    def test_create_example_fit(self):
        example = dev.example_fit(
            name="datos",
            enters=[[1, 2]],
            results=[[3]]
        )
        self.assertEqual(example.name, "datos")
    def test_invalid_neural_name(self):
        with self.assertRaises(ValueError):
            dev.neural(
                name=123,
                activation="relu",
                layers=1,
                enters=2,
                results=1
            )
    def test_invalid_neural_layers(self):
        with self.assertRaises(ValueError):
            dev.neural(
                name="red",
                activation="relu",
                layers="dos",
                enters=2,
                results=1
            )
    def test_invalid_activation(self):
        with self.assertRaises(ValueError):
            dev.neural(
                name="red",
                activation=123,
                layers=1,
                enters=2,
                results=1
            )
    def test_invalid_example_fit_name(self):
        with self.assertRaises(ValueError):
            dev.example_fit(
                name=123,
                enters=[],
                results=[]
            )
# =========================================================
# Pruebas de creación y edición de redes
# =========================================================
class TestNetworkOperations(NeuralTestCase):
    def test_create_network(self):
        self.create_network()
        with dev.neural_integration() as nn:
            red = nn._charge_network("red_test")
        self.assertIsNotNone(red)
        self.assertEqual(red.name, "red_test")
    def test_create_network_invalid_layers(self):
        with dev.neural_integration() as nn:
            with self.assertRaises(ValueError):
                nn.create_network(
                    name="red",
                    activation="relu",
                    layers=3,
                    enters=2,
                    results=1,
                    layers_sizes=[2, 2]
                )
    def test_edit_network(self):
        self.create_network()
        with dev.neural_integration() as nn:
            nn.edit_network(
                name="red_test",
                activation="tanh",
                layers=2,
                enters=2,
                results=1,
                layers_sizes=[3, 2]
            )
            red = nn._charge_network("red_test")
        self.assertEqual(red.activation, dev.Activation.tanh)
    def test_edit_missing_network(self):
        with dev.neural_integration() as nn:
            with self.assertRaises((ValueError, RuntimeError)):
                nn.edit_network(
                    name="red_test",
                    activation="tanh",
                    layers=2,
                    enters=2,
                    results=1,
                    layers_sizes=[3, 2]
                )
    def test_delete_network(self):
        self.create_network()
        with dev.neural_integration() as nn:
            nn.delete_network("red_test")
            red = nn._charge_network("red_test")
        self.assertIsNone(red)
# =========================================================
# Pruebas de listas de entrenamiento
# =========================================================
class TestTrainingLists(NeuralTestCase):
    def test_create_training_list(self):
        self.create_training()
        with dev.neural_integration() as nn:
            lista = nn._charge_list("datos_test")
        self.assertIsNotNone(lista)
        self.assertEqual(lista.name, "datos_test")
    def test_add_to_training_list(self):
        self.create_training()
        with dev.neural_integration() as nn:
            result = nn.add_to_training_list(
                name="datos_test",
                enters=[[2, 2]],
                results=[[1]]
            )
            lista = nn._charge_list("datos_test")
        self.assertEqual(result, "Pruebas agregadas correctamente")
        self.assertEqual(len(lista.enters), 3)
    def test_delete_from_training_list(self):
        self.create_training()
        with dev.neural_integration() as nn:
            nn.delete_from_training_list(
                name="datos_test",
                enters=[[0, 0]]
            )
            lista = nn._charge_list("datos_test")
        self.assertEqual(len(lista.enters), 1)
    def test_delete_training_list(self):
        self.create_training()
        with dev.neural_integration() as nn:
            nn.delete_training_list("datos_test")
            lista = nn._charge_list("datos_test")
        self.assertIsNone(lista)
# =========================================================
# Pruebas de funciones de activación
# =========================================================
class TestActivations(NeuralTestCase):
    def test_relu(self):
        self.assertEqual(
            dev.neural_integration._activation(
                dev.neural_integration,
                "relu",
                -2
            ),
            0
        )
    def test_sigmoid(self):
        result = dev.neural_integration._activation(
            dev.neural_integration,
            "sigmoid",
            0
        )
        self.assertAlmostEqual(result, 0.5)
    def test_tanh(self):
        result = dev.neural_integration._activation(
            dev.neural_integration,
            "tanh",
            0
        )
        self.assertAlmostEqual(result, 0)
    def test_none_activation(self):
        result = dev.neural_integration._activation(
            dev.neural_integration,
            "none",
            5
        )
        self.assertEqual(result, 5)
# =========================================================
# Pruebas de expresiones lambda
# =========================================================
class TestLambda(NeuralTestCase):
    def test_lambda_basic(self):
        function = dev.neural_integration.texto_a_lambda(
            dev.neural_integration,
            "lambda x: x * 2"
        )
        self.assertEqual(function(3), 6)
    def test_lambda_math_function(self):
        function = dev.neural_integration.texto_a_lambda(
            dev.neural_integration,
            "lambda x: sin(x)"
        )
        self.assertAlmostEqual(function(0), 0)
    def test_lambda_reject_unsafe_expression(self):
        with self.assertRaises((ValueError, SyntaxError)):
            dev.neural_integration.texto_a_lambda(
                dev.neural_integration,
                "lambda x: __import__('os')"
            )
# =========================================================
# Pruebas de ejecución
# =========================================================
class TestNetworkExecution(NeuralTestCase):
    def test_execute_network(self):
        self.create_network()
        with dev.neural_integration() as nn:
            result = nn.execute_network(
                "red_test",
                [1, 2]
            )
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 1)
    def test_execute_missing_network(self):
        with dev.neural_integration() as nn:
            result = nn.execute_network(
                "inexistente",
                [1, 2]
            )
        self.assertEqual(result, [])
    def test_execute_invalid_input_size(self):
        self.create_network()
        with dev.neural_integration() as nn:
            with self.assertRaises(ValueError):
                nn.execute_network(
                    "red_test",
                    [1]
                )
# =========================================================
# Pruebas de entrenamiento
# =========================================================
class TestNetworkTraining(NeuralTestCase):
    def test_train_missing_network(self):
        self.create_training()
        with dev.neural_integration() as nn:
            result = nn.train_network(
                "inexistente",
                "datos_test"
            )
        self.assertIsInstance(result, str)
    def test_train_missing_list(self):
        self.create_network()
        with dev.neural_integration() as nn:
            result = nn.train_network(
                "red_test",
                "inexistente"
            )
        self.assertIsInstance(result, str)
    def test_train_invalid_learning_rate(self):
        self.create_network()
        self.create_training()
        with dev.neural_integration() as nn:
            result = nn.train_network(
                "red_test",
                "datos_test",
                constante=-1
            )
        self.assertIsInstance(result, str)
    def test_train_invalid_epochs(self):
        self.create_network()
        self.create_training()
        with dev.neural_integration() as nn:
            result = nn.train_network(
                "red_test",
                "datos_test",
                epochs=0
            )
        self.assertIsInstance(result, str)
if __name__ == "__main__":
    unittest.main()