from src.modules.dummy.dummy_cpu import DummyCpuModule
from src.modules.dummy.dummy_gpu import DummyGpuModule
from src.modules.dummy.dummy_ram import DummyRamModule
from src.modules.dummy.dummy_net import DummyNetModule
from src.modules.dummy.dummy_failing import DummyFailingModule
from src.modules.cpu_module import CpuModule
from src.modules.fans_module import FansModule
from src.modules.module_registry import ModuleRegistry


def register_default_modules() -> None:
    """Registers built-in modules into ModuleRegistry."""
    ModuleRegistry.register(CpuModule)
    ModuleRegistry.register(FansModule)
    ModuleRegistry.register(DummyCpuModule)
    ModuleRegistry.register(DummyGpuModule)
    ModuleRegistry.register(DummyRamModule)
    ModuleRegistry.register(DummyNetModule)
    ModuleRegistry.register(DummyFailingModule)
