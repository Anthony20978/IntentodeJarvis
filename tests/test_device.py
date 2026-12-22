import unittest
from types import SimpleNamespace
from unittest.mock import patch
from jarvis.ai.device import DeviceManager
class FakeNumpy:
    float32 = "float32"
    float64 = "float64"
    @staticmethod
    def asarray(data, dtype=None):
        return {"data": data, "dtype": dtype}
class FakeCupy(FakeNumpy):
    @staticmethod
    def asnumpy(data):
        return data
def create_fake_cupy(device_count=1):
    return SimpleNamespace(
        cuda=SimpleNamespace(
            runtime=SimpleNamespace(
                getDeviceCount=lambda: device_count,
                getDeviceProperties=lambda device_id: {"name": b"Fake GPU"},
            ),
            Device=lambda: SimpleNamespace(id=0),
            Stream=SimpleNamespace(
                null=SimpleNamespace(synchronize=lambda: None)
            ),
        ),
        asarray=FakeCupy.asarray,
        asnumpy=FakeCupy.asnumpy,
        float32=FakeCupy.float32,
        float64=FakeCupy.float64,
    )
class TestDeviceManager(unittest.TestCase):
    def create_manager(self, device="auto", precision="float32", cupy=None):
        modules = {
            "numpy": FakeNumpy,
            "cupy": cupy,
        }
        with patch.object(
            DeviceManager,
            "_load_module",
            side_effect=lambda name: modules[name],
        ):
            return DeviceManager(device=device, precision=precision)
    def test_auto_selects_cpu_without_cuda(self):
        manager = self.create_manager(cupy=None)
        self.assertEqual(manager.device, "cpu")
        self.assertFalse(manager.cuda_available)
    def test_auto_selects_cuda_when_available(self):
        manager = self.create_manager(cupy=create_fake_cupy())
        self.assertEqual(manager.device, "cuda")
        self.assertTrue(manager.cuda_available)
    def test_cpu_can_be_forced(self):
        manager = self.create_manager(device="cpu", cupy=create_fake_cupy())
        self.assertEqual(manager.device, "cpu")
    def test_cuda_requires_available_device(self):
        with self.assertRaises(RuntimeError):
            self.create_manager(device="cuda", cupy=None)
    def test_cuda_rejects_zero_devices(self):
        with self.assertRaises(RuntimeError):
            self.create_manager(
                device="cuda",
                cupy=create_fake_cupy(device_count=0),
            )
    def test_invalid_device_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_manager(device="unknown")
    def test_invalid_precision_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_manager(precision="float16")
    def test_float32_precision(self):
        manager = self.create_manager(precision="float32")
        self.assertEqual(manager.dtype, "float32")
    def test_float64_precision(self):
        manager = self.create_manager(precision="float64")
        self.assertEqual(manager.dtype, "float64")
    def test_array_uses_configured_precision(self):
        manager = self.create_manager(precision="float32")
        result = manager.array([1, 2, 3])
        self.assertEqual(result["dtype"], "float32")
    def test_to_list_converts_numpy_array(self):
        manager = self.create_manager()
        self.assertEqual(manager.to_list([1, 2, 3]), [1, 2, 3])
    def test_device_info_contains_precision(self):
        manager = self.create_manager(device="cpu", precision="float64")
        info = manager.get_device_info()
        self.assertEqual(info["device"], "cpu")
        self.assertEqual(info["precision"], "float64")
    def test_cuda_device_info(self):
        manager = self.create_manager(
            device="cuda",
            cupy=create_fake_cupy(),
        )
        info = manager.get_device_info()
        self.assertEqual(info["name"], "Fake GPU")
        self.assertEqual(info["precision"], "float32")
if __name__ == "__main__":
    unittest.main()