from pathlib import Path

from conan import ConanFile
from conan.errors import ConanException, ConanInvalidConfiguration
from conan.tools.apple import fix_apple_shared_install_name
from conan.tools.build import cross_building
from conan.tools.files import check_sha256, copy, replace_in_file, trim_conandata, unzip
from conan.tools.gnu import Autotools, AutotoolsToolchain
from conan.tools.layout import basic_layout
from conan.tools.microsoft import unix_path


class JemallocConan(ConanFile):
    name = "jemalloc"
    description = "jemalloc memory allocator with explicit je_ allocation APIs"
    homepage = "https://jemalloc.net/"
    license = "BSD-2-Clause"
    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {"shared": [True, False]}
    default_options = {"shared": False}
    no_copy_source = True

    def set_version(self):
        self.version = self.version or self.conan_data["default_version"]

    def configure(self):
        self.win_bash = self.settings.os == "Windows"
        self.settings.rm_safe("compiler.cppstd")
        self.settings.rm_safe("compiler.libcxx")

    def build_requirements(self):
        if self.win_bash and not self.conf.get("tools.microsoft.bash:path"):
            self.tool_requires("msys2-build-tools/2026.11.20")

    def _verify_archive(self):
        sources = self.conan_data["sources"]
        version = str(self.version)
        if version not in sources:
            supported = ", ".join(sorted(sources))
            raise ConanException(f"jemalloc version {version} is not listed in conandata.yml. Available: {supported}")
        source = sources[version]
        archive = Path(self.recipe_folder) / "upstream" / source["filename"]
        check_sha256(self, str(archive), source["sha256"])
        self.output.info(f"Verified SHA-256 {source['sha256']}  {archive}")
        return archive

    def export(self):
        # Keep the archive with the recipe so validate() can check binary cache hits.
        archive = self._verify_archive()
        copy(self, archive.relative_to(self.recipe_folder).as_posix(),
             src=self.recipe_folder, dst=self.export_folder)
        trim_conandata(self)

    def validate(self):
        if self.settings.os not in ("Windows", "Linux", "Macos") or cross_building(self):
            raise ConanInvalidConfiguration("This jemalloc recipe targets native Windows, Linux and macOS builds.")
        if self.settings.os == "Windows":
            if self.settings.compiler != "msvc" or self.settings.arch not in ("x86_64", "x86"):
                raise ConanInvalidConfiguration("Windows jemalloc requires x64 or x86 MSVC.")
            if self.options.shared and self.settings.compiler.runtime != "dynamic":
                raise ConanInvalidConfiguration("The jemalloc DLL requires the dynamic MSVC runtime.")
            runtime_type = "Debug" if self.settings.build_type == "Debug" else "Release"
            if self.settings.compiler.runtime_type != runtime_type:
                raise ConanInvalidConfiguration("Select the MSVC runtime_type matching the jemalloc build configuration.")
        self._verify_archive()

    def layout(self):
        basic_layout(self, build_folder="b")

    def generate(self):
        toolchain = AutotoolsToolchain(self)
        toolchain.configure_args.extend([
            "--disable-autogen",
            "--disable-doc",
            "--disable-cxx",
            "--disable-prof",
            "--disable-zone-allocator",
            "--with-version=VERSION",
            "--with-jemalloc-prefix=je_",
            "--enable-debug" if self.settings.build_type == "Debug" else "--disable-debug",
        ])
        env = toolchain.environment()
        if self.win_bash:
            bash = self.conf.get("tools.microsoft.bash:path", check_type=str)
            subsystem = self.conf.get("tools.microsoft.bash:subsystem", check_type=str)
            if not bash or not subsystem or subsystem.split("-", 1)[0] != "msys2":
                raise ConanException("Configure local MSYS2 using tools.microsoft.bash:path and "
                                     "tools.microsoft.bash:subsystem=msys2 in the host profile.")
            env.define("AR", "lib.exe")
            env.define("RANLIB", ":")
        toolchain.generate(env)

    def build(self):
        archive = self._verify_archive()
        source = Path(self.build_folder) / "src"
        unzip(self, str(archive), str(source), strip_root=True, keep_permissions=True)
        autotools = Autotools(self)
        autotools.configure(build_script_folder=str(source), args=["--srcdir=src"])
        autotools.make(target="build_lib")

    def package(self):
        source = Path(self.build_folder) / "src"
        package = Path(self.package_folder)
        copy(self, "COPYING", src=source, dst=package / "licenses", excludes=("*/*",))
        autotools = Autotools(self)
        destdir = f'"DESTDIR={unix_path(self, self.package_folder)}"'
        autotools.install(args=[destdir], target="install_include")
        if self.win_bash:
            outputs = Path(self.build_folder) / "lib"
            copy(self, "jemalloc.lib" if self.options.shared else "jemalloc_s.lib",
                 src=outputs, dst=package / "lib")
            if self.options.shared:
                copy(self, "jemalloc.dll", src=outputs, dst=package / "bin")
            # Keep the upstream MSVC strings.h shim private to the installed header.
            headers = package / "include" / "jemalloc"
            copy(self, "strings.h", src=source / "include" / "msvc_compat", dst=headers / "msvc_compat")
            replace_in_file(self, str(headers / "jemalloc.h"), "#include <strings.h>",
                            '#include "msvc_compat/strings.h"')
        else:
            target = "install_lib_shared" if self.options.shared else "install_lib_static"
            autotools.install(args=[destdir], target=target)
            fix_apple_shared_install_name(self)

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "jemalloc")
        self.cpp_info.set_property("cmake_target_name", "jemalloc::jemalloc")
        self.cpp_info.set_property("pkg_config_name", "jemalloc")
        if self.settings.os == "Windows":
            self.cpp_info.libs = ["jemalloc" if self.options.shared else "jemalloc_s"]
            if not self.options.shared:
                self.cpp_info.defines = ["JEMALLOC_EXPORT="]
        else:
            self.cpp_info.libs = ["jemalloc" if self.options.shared else "jemalloc_pic"]
            if self.settings.os == "Linux":
                self.cpp_info.system_libs = ["dl", "pthread", "rt", "m"]
