import os

from conan import ConanFile
from conan.tools.build import can_run
from conan.tools.cmake import CMake, CMakeToolchain, cmake_layout


class LlvmSdkTest(ConanFile):
    settings = "os", "arch", "compiler", "build_type"
    test_type = "explicit"

    def requirements(self):
        self.requires(self.tested_reference_str)

    def layout(self):
        cmake_layout(self)

    def generate(self):
        toolchain = CMakeToolchain(self)
        sdk = self.dependencies["llvm-sdk"]
        toolchain.cache_variables["LLVM_SDK_VERSION"] = str(sdk.ref.version)
        toolchain.cache_variables["LLVM_SDK_SHARED"] = bool(sdk.options.get_safe("shared", False))
        toolchain.generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def test(self):
        if can_run(self):
            executable = os.path.join(self.cpp.build.bindir, "llvm_sdk_jit")
            self.run(f'"{executable}"', env="conanrun")
