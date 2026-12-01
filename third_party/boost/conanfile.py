from pathlib import Path

from conan import ConanFile
from conan.errors import ConanException, ConanInvalidConfiguration
from conan.tools.build import check_min_cppstd
from conan.tools.cmake import CMake, CMakeToolchain, cmake_layout
from conan.tools.files import check_sha256, copy, trim_conandata, unzip


class BoostConan(ConanFile):
    name = "boost"
    description = "Boost C++ libraries and their upstream CMake targets"
    homepage = "https://www.boost.org/"
    license = "BSL-1.0"
    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {"shared": [True, False], "fPIC": [True, False]}
    default_options = {"shared": False, "fPIC": True}
    no_copy_source = True

    def set_version(self):
        self.version = self.version or self.conan_data["default_version"]

    def config_options(self):
        if self.settings.os == "Windows":
            self.options.rm_safe("fPIC")

    def configure(self):
        if self.options.shared:
            self.options.rm_safe("fPIC")

    def _verify_sources(self):
        sources = self.conan_data["sources"]
        version = str(self.version)
        if version not in sources:
            supported = ", ".join(sorted(sources))
            raise ConanException(f"Boost version {version} is not listed in conandata.yml. Available: {supported}")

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
        # The recipe cache is available to validate(), including on binary cache hits.
        for source in self._verify_sources():
            copy(self, source.relative_to(self.recipe_folder).as_posix(),
                 src=self.recipe_folder, dst=self.export_folder)
        trim_conandata(self)

    def validate(self):
        check_min_cppstd(self, "17")
        if self.settings.compiler == "msvc":
            runtime_type = "Debug" if self.settings.build_type == "Debug" else "Release"
            if self.settings.compiler.runtime_type != runtime_type:
                raise ConanInvalidConfiguration("Select the MSVC runtime_type matching the Boost build configuration.")
        self._verify_sources()

    def layout(self):
        cmake_layout(self, generator="Ninja")

    def generate(self):
        toolchain = CMakeToolchain(self, generator="Ninja")
        toolchain.cache_variables.update({
            "BUILD_TESTING": False,
            "BOOST_INSTALL_LAYOUT": "system",
            "CMAKE_INSTALL_LIBDIR": "lib",
            "FETCHCONTENT_FULLY_DISCONNECTED": True,
            "BOOST_ENABLE_MPI": False,
            "BOOST_ENABLE_PYTHON": False,
            "BOOST_EXCLUDE_LIBRARIES": "mysql;redis",
            "CMAKE_DISABLE_FIND_PACKAGE_ICU": True,
            "CMAKE_DISABLE_FIND_PACKAGE_OpenSSL": True,
            "BOOST_IOSTREAMS_ENABLE_ZLIB": False,
            "BOOST_IOSTREAMS_ENABLE_BZIP2": False,
            "BOOST_IOSTREAMS_ENABLE_LZMA": False,
            "BOOST_IOSTREAMS_ENABLE_ZSTD": False,
            "BOOST_LOCALE_ENABLE_ICU": False,
            "BOOST_LOCALE_ENABLE_ICONV": False,
            "BOOST_STACKTRACE_ENABLE_BACKTRACE": False,
        })
        toolchain.generate()

    def build(self):
        archive, _ = self._verify_sources()
        source = Path(self.build_folder) / "src"
        # Math test fixtures are unused and can exceed Windows MAX_PATH.
        unzip(self, str(archive), str(source), strip_root=True, excludes=("*/libs/math/test/*",))
        cmake = CMake(self)
        cmake.configure(build_script_folder=str(source))
        cmake.build()

    def package(self):
        CMake(self).install()
        copy(self, "LICENSE_1_0.txt", src=Path(self.build_folder) / "src",
             dst=Path(self.package_folder) / "licenses", excludes=("*/*",))

    def package_info(self):
        self.cpp_info.builddirs = ["lib/cmake"]
        self.cpp_info.set_property("cmake_find_mode", "none")
