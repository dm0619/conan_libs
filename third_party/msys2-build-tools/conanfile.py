import os
from pathlib import Path
import subprocess

from conan import ConanFile
from conan.errors import ConanInvalidConfiguration
from conan.tools.files import check_sha256, copy, trim_conandata


class Msys2BuildToolsConan(ConanFile):
    name = "msys2-build-tools"
    description = "MSYS2 Bash, GNU Make and diffutils for Windows builds"
    homepage = "https://www.msys2.org/"
    package_type = "application"
    settings = "os", "arch"

    def set_version(self):
        self.version = self.version or self.conan_data["default_version"]

    def _verified_archives(self):
        archives = {}
        for name, info in self.conan_data["sources"][str(self.version)].items():
            archive = Path(self.recipe_folder) / "upstream" / info["filename"]
            check_sha256(self, str(archive), info["sha256"])
            archives[name] = archive
        return archives

    def export(self):
        for archive in self._verified_archives().values():
            destination = str(Path(self.export_folder) / "upstream")
            copy(self, archive.name, src=str(archive.parent), dst=destination)
            copy(self, archive.name + ".sha256", src=str(archive.parent), dst=destination)
        trim_conandata(self)

    def validate(self):
        if self.settings.os != "Windows" or self.settings.arch != "x86_64":
            raise ConanInvalidConfiguration("These MSYS2 tools run on Windows x86_64.")
        self._verified_archives()

    def package(self):
        archives = self._verified_archives()
        # Keep MSVC's link.exe on PATH and skip interactive first-login setup.
        windows_tar = Path(os.environ["SystemRoot"]) / "System32" / "tar.exe"
        subprocess.run([windows_tar, "-xf", archives["base"], "--exclude", "msys64/usr/bin/link.exe",
                        "--exclude", "msys64/etc/post-install/*.post"], cwd=self.package_folder, check=True)
        root = Path(self.package_folder) / "msys64"
        # The bundled bsdtar supports the zstd compression used by MSYS2 packages.
        for name in ("make", "diffutils"):
            subprocess.run([root / "usr/bin/bsdtar.exe", "-xf", archives[name].as_posix(), "usr"],
                           cwd=root, check=True)

    def package_info(self):
        self.cpp_info.includedirs = []
        self.cpp_info.libdirs = []
        self.cpp_info.bindirs = ["msys64/usr/bin"]
        bash = Path(self.package_folder) / "msys64/usr/bin/bash.exe"
        self.conf_info.define("tools.microsoft.bash:path", str(bash))
        self.conf_info.define("tools.microsoft.bash:subsystem", "msys2")
