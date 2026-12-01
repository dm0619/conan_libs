from pathlib import Path

from conan import ConanFile
from conan.errors import ConanException, ConanInvalidConfiguration
from conan.tools.build import check_min_cppstd, cross_building
from conan.tools.cmake import CMake, CMakeToolchain, cmake_layout
from conan.tools.files import check_sha256, copy, trim_conandata, unzip


class QtConan(ConanFile):
    name = "qt"
    description = "Qt Framework C++ development libraries, plugins and tools"
    homepage = "https://www.qt.io/"
    license = "LGPL-3.0-only", "GPL-2.0-only", "GPL-3.0-only"
    package_type = "shared-library"
    settings = "os", "arch", "compiler", "build_type"
    no_copy_source = True

    def set_version(self):
        self.version = self.version or self.conan_data["default_version"]

    def _verify_sources(self):
        sources = self.conan_data["sources"]
        version = str(self.version)
        if version not in sources:
            supported = ", ".join(sorted(sources))
            raise ConanException(f"Qt version {version} is not listed in conandata.yml. Available: {supported}")

        source = sources[version]
        upstream = Path(self.recipe_folder) / "upstream"
        archive = upstream / source["filename"]
        checksum = upstream / source["checksum_filename"]
        if archive.is_file() and archive.stat().st_size < 1024:
            if archive.read_bytes().startswith(b"version https://git-lfs.github.com/spec/v1\n"):
                raise ConanException(f"{archive.name} is a Git LFS pointer. Run git lfs pull before exporting.")
        check_sha256(self, str(archive), source["sha256"])
        check_sha256(self, str(checksum), source["checksum_sha256"])
        self.output.info(f"Verified SHA-256 {source['sha256']}  {archive}")
        return archive, checksum

    def export(self):
        # Include the archive in the recipe cache so validate() can verify binary cache hits.
        for source in self._verify_sources():
            relative_path = source.relative_to(self.recipe_folder).as_posix()
            copy(self, relative_path, src=self.recipe_folder, dst=self.export_folder)
        trim_conandata(self)

    def validate(self):
        platform = (str(self.settings.os), str(self.settings.arch), str(self.settings.compiler))
        if platform != ("Windows", "x86_64", "msvc") or cross_building(self):
            raise ConanInvalidConfiguration("This Qt recipe supports native Windows x64 with MSVC.")
        if self.settings.build_type not in ("Release", "Debug"):
            raise ConanInvalidConfiguration("Qt supports Release and Debug host profiles.")
        if self.settings.compiler.runtime != "dynamic":
            raise ConanInvalidConfiguration("Shared Qt requires the dynamic MSVC runtime.")
        if self.settings.compiler.runtime_type != self.settings.build_type:
            raise ConanInvalidConfiguration("The MSVC runtime_type must match the Qt build_type.")
        check_min_cppstd(self, "17")
        self._verify_sources()

    def layout(self):
        cmake_layout(self, generator="Ninja")
        # Qt's generated Windows paths can exceed MAX_PATH under build/Release.
        build = "d" if self.settings.build_type == "Debug" else "r"
        self.folders.build = build
        self.folders.generators = f"{build}/g"

    def generate(self):
        toolchain = CMakeToolchain(self, generator="Ninja")
        # Qt's platform detection reads the toolchain before CMake's project() resolves it.
        toolchain.absolute_paths = True
        toolchain.cache_variables.update({
            "BUILD_SHARED_LIBS": True,
            "INSTALL_LIBDIR": "lib",
            "QT_BUILD_EXAMPLES": False,
            "QT_BUILD_TESTS": False,
            "QT_BUILD_DOCS": False,
            "QT_ALLOW_DOWNLOAD": False,
            "FETCHCONTENT_FULLY_DISCONNECTED": True,
            # Qt OpenAPI invokes Maven without offline mode when its generator is found.
            "CMAKE_DISABLE_FIND_PACKAGE_WrapOpenAPIGenerator": True,
            "FEATURE_static_runtime": False,
            "FEATURE_static_compiler_runtime": False,
            "FEATURE_system_zlib": False,
            "FEATURE_system_pcre2": False,
            "FEATURE_system_doubleconversion": False,
            "FEATURE_system_libb2": False,
            "FEATURE_system_freetype": False,
            "FEATURE_system_harfbuzz": False,
            "FEATURE_system_png": False,
            "FEATURE_system_jpeg": False,
            "FEATURE_system_textmarkdownreader": False,
            "FEATURE_icu": False,
            "FEATURE_zstd": False,
            "FEATURE_brotli": False,
            "FEATURE_dbus": False,
            "INPUT_openssl": "no",
            "FEATURE_schannel": True,
            "FEATURE_sql_db2": False,
            "FEATURE_sql_ibase": False,
            "FEATURE_sql_mimer": False,
            "FEATURE_sql_mysql": False,
            "FEATURE_sql_odbc": False,
            "FEATURE_sql_oci": False,
            "FEATURE_sql_psql": False,
            "FEATURE_system_sqlite": False,
        })
        toolchain.generate()

    def build(self):
        archive, _ = self._verify_sources()
        source = Path(self.build_folder) / "src"
        unzip(self, str(archive), str(source), strip_root=True)
        cmake = CMake(self)
        cmake.configure(build_script_folder=str(source))
        cmake.build()

    def package(self):
        CMake(self).install()
        source = Path(self.build_folder) / "src"
        licenses = Path(self.package_folder) / "licenses"
        copy(self, "*", src=source / "LICENSES", dst=licenses)
        for module_licenses in sorted(source.glob("qt*/LICENSES")):
            copy(self, "*", src=module_licenses, dst=licenses / module_licenses.parent.name)

    def package_info(self):
        self.cpp_info.builddirs = ["lib/cmake"]
        self.cpp_info.set_property("cmake_find_mode", "none")
