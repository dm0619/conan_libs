from pathlib import Path

from conan import ConanFile
from conan.errors import ConanException, ConanInvalidConfiguration
from conan.tools.build import check_min_cppstd, cross_building
from conan.tools.cmake import CMake, CMakeToolchain, cmake_layout
from conan.tools.files import check_sha256, copy, trim_conandata, unzip


class LLVMConan(ConanFile):
    name = "llvm-sdk"
    homepage = "https://llvm.org/"
    license = "Apache-2.0 WITH LLVM-exception"
    description = "LLVM and Clang C++ development SDK"
    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {"shared": [True, False]}
    default_options = {"shared": False}
    no_copy_source = True

    def set_version(self):
        self.version = self.version or self.conan_data["default_version"]

    def _verify_sources(self):
        sources = self.conan_data["sources"]
        version = str(self.version)
        if version not in sources:
            supported = ", ".join(sorted(sources))
            raise ConanException(f"LLVM SDK version {version} is not listed in conandata.yml. Available: {supported}")
        source = sources[version]
        upstream = Path(self.recipe_folder) / "upstream"
        archive = upstream / source["filename"]
        signature = upstream / source["signature_filename"]
        check_sha256(self, str(archive), source["sha256"])
        check_sha256(self, str(signature), source["signature_sha256"])
        self.output.info(f"Verified SHA-256 {source['sha256']}  {archive}")
        return archive, signature

    def export(self):
        # Recipe exports are available to validate() on binary cache hits.
        for source in self._verify_sources():
            relative_path = source.relative_to(self.recipe_folder).as_posix()
            copy(self, relative_path, src=self.recipe_folder, dst=self.export_folder)
        trim_conandata(self)

    def validate(self):
        matrix = {("Windows", "x86_64", "msvc"), ("Macos", "armv8", "apple-clang"),
                  ("Linux", "x86_64", "gcc")}
        platform = (str(self.settings.os), str(self.settings.arch), str(self.settings.compiler))
        if platform not in matrix or cross_building(self):
            raise ConanInvalidConfiguration(
                "LLVM SDK supports native Windows x64/MSVC, macOS arm64/Apple Clang, and Linux x64/GCC."
            )
        if self.settings.build_type not in ("Release", "Debug"):
            raise ConanInvalidConfiguration("LLVM SDK supports Release and Debug host profiles.")
        if self.settings.os == "Windows" and self.options.shared:
            raise ConanInvalidConfiguration(
                "LLVM 23.1.6 lacks the required Clang C++ DLL exports with MSVC. "
                "See https://github.com/llvm/llvm-project/issues/238871."
            )
        if (self.settings.compiler == "msvc" and
                self.settings.compiler.runtime_type != self.settings.build_type):
            raise ConanInvalidConfiguration("The MSVC runtime_type must match the LLVM SDK build_type.")
        if self.settings.compiler.get_safe("cppstd"):
            check_min_cppstd(self, "17")
        self._verify_sources()

    def layout(self):
        cmake_layout(self, generator="Ninja")

    def generate(self):
        toolchain = CMakeToolchain(self, generator="Ninja")
        shared = bool(self.options.shared)
        if self.settings.compiler == "msvc":
            toolchain.extra_cflags.append("/utf-8")
            toolchain.extra_cxxflags.append("/utf-8")
            if self.settings.build_type == "Debug":
                # Keep debug symbols with the installed .lib files.
                toolchain.variables["CMAKE_MSVC_DEBUG_INFORMATION_FORMAT"] = "Embedded"
        toolchain.variables.update({
            "LLVM_ENABLE_PROJECTS": "clang",
            "LLVM_TARGETS_TO_BUILD": "AArch64" if self.settings.arch == "armv8" else "X86",
            "LLVM_FORCE_VC_REVISION": self.conan_data["sources"][str(self.version)]["commit"],
            "LLVM_FORCE_VC_REPOSITORY": "https://github.com/llvm/llvm-project.git",
            "CMAKE_INSTALL_LIBDIR": "lib",
            "CMAKE_INSTALL_PACKAGEDIR": "lib/cmake",
            "BUILD_SHARED_LIBS": False,
            "LLVM_BUILD_LLVM_DYLIB": shared,
            "LLVM_LINK_LLVM_DYLIB": shared,
            "LLVM_BUILD_LLVM_C_DYLIB": False,
            "LLVM_INCLUDE_TESTS": False,
            "LLVM_INCLUDE_EXAMPLES": False,
            "LLVM_INCLUDE_BENCHMARKS": False,
            "LLVM_INCLUDE_DOCS": False,
            "LLVM_INCLUDE_RUNTIMES": False,
            "LLVM_BUILD_TOOLS": False,
            "LLVM_BUILD_UTILS": False,
            "LLVM_TOOL_LTO_BUILD": False,
            "LLVM_TOOL_REMARKS_SHLIB_BUILD": False,
            "CLANG_BUILD_TOOLS": False,
            "CLANG_TOOL_DRIVER_BUILD": False,
            "CLANG_TOOL_CLANG_SHLIB_BUILD": shared,
            "CLANG_LINK_CLANG_DYLIB": shared,
            "CLANG_TOOL_LIBCLANG_BUILD": False,
            "CLANG_ENABLE_CIR": False,
            "CLANG_ENABLE_STATIC_ANALYZER": False,
            "LLVM_ENABLE_DIA_SDK": False,
            "LLVM_ENABLE_BINDINGS": False,
            "LLVM_ENABLE_ZLIB": "OFF",
            "LLVM_ENABLE_ZSTD": "OFF",
            "LLVM_ENABLE_LIBXML2": "OFF",
            "LLVM_ENABLE_LIBEDIT": False,
            "LLVM_ENABLE_LIBPFM": False,
            "LLVM_ENABLE_FFI": False,
            "LLVM_ENABLE_CURL": "OFF",
            "LLVM_ENABLE_HTTPLIB": "OFF",
            "LLVM_ENABLE_Z3_SOLVER": False,
            "LLVM_ENABLE_RTTI": True,
            "LLVM_PARALLEL_LINK_JOBS": 2,
        })
        toolchain.generate()

    def build(self):
        archive, _ = self._verify_sources()
        destination = Path(self.build_folder) / "src"
        # Omit test fixtures and MLGO script symlinks, retaining the MLGO CMake files.
        unzip(self, str(archive), str(destination), strip_root=True,
              excludes=("*/clang/test/*", "*/lldb/test/*",
                        "*/llvm/utils/mlgo-utils/combine_training_corpus.py",
                        "*/llvm/utils/mlgo-utils/extract_ir.py",
                        "*/llvm/utils/mlgo-utils/make_corpus.py"))
        cmake = CMake(self)
        cmake.configure(build_script_folder=str(destination / "llvm"))
        cmake.build(target=["all", "clang-resource-headers"])

    def package(self):
        CMake(self).install()
        source = Path(self.build_folder) / "src"
        for project in ("llvm", "clang"):
            copy(self, "LICENSE.TXT", src=source / project,
                 dst=Path(self.package_folder) / "licenses" / project, excludes=("*/*",))

    def package_info(self):
        self.cpp_info.builddirs = ["lib/cmake/llvm", "lib/cmake/clang"]
        self.cpp_info.set_property("cmake_find_mode", "none")
