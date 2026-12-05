# jemalloc 5.4.0

Conan 包引用为 `jemalloc/5.4.0`。默认构建静态库，可用 `-o:h "jemalloc/*:shared=True"` 选择动态库。配方按工具链、Debug/Release 和链接方式分别打包。应用通过 `je_malloc`、`je_free`、`je_mallctl` 等接口显式使用 jemalloc。配方关闭 C++ `new`/`delete` 集成、macOS 默认分配区接管和堆分析功能。

## 构建环境

- Windows 使用 MSVC x64 或 x86 和对应的 Windows SDK。在 Windows x64 构建机上，配方通过 `tool_requires` 自动获取仓库内的 [MSYS2 构建工具](../msys2-build-tools/README.md)。使用默认 profile 即可运行下列 Windows CMD 命令。
- Linux 使用本机 C/C++ 工具链、POSIX shell 和 GNU Make。macOS 使用 Apple Clang、Xcode Command Line Tools 和 GNU Make。两者使用仓库归档内自带的 `configure`。
- 消费项目使用 Conan 2 和 CMake 3.20 或更新版本。使用 Visual Studio 2026 CMake 生成器时，CMake 需为 4.2 或更新版本。[jemalloc 官方构建说明](https://github.com/jemalloc/jemalloc/blob/5.4.0/INSTALL.md)

如需沿用本机的 MSYS2，在其中安装 GNU Make 和 diffutils，再在 Conan **host profile** 的 `[conf]` 段显式指定 Bash。配方会使用该安装。下面以默认安装位置为例。

```ini
[conf]
tools.microsoft.bash:subsystem=msys2
tools.microsoft.bash:path=C:/msys64/usr/bin/bash.exe
```

可以运行 `conan profile path default` 查询默认 profile 的文件位置。请确保 `compiler.runtime_type` 与消费项目的 CRT 匹配。MSVC 动态库必须使用动态 CRT，静态库可按照 profile 使用动态或静态 CRT。

## 导出和安装

在依赖仓库根目录运行 `export_all.bat`（Windows CMD）或 `sh ./export_all.sh`（macOS、Linux）。导出成功后，进入消费项目，将下面的配置合并到 `conanfile.txt`。

```ini
[requires]
jemalloc/5.4.0

[generators]
CMakeDeps
CMakeToolchain
VirtualRunEnv
```

使用 `conanfile.py` 时，在现有配方中声明 `requires = "jemalloc/5.4.0"` 和 `generators = "CMakeDeps", "CMakeToolchain", "VirtualRunEnv"`，并保留消费项目的 `os`、`arch`、`compiler`、`build_type` 设置。

使用默认 profile 安装。当默认 profile 为 Release 时，下面的命令安装 Release 静态包。

```cmd
conan install . --no-remote --build=missing -of ./build
```

Windows MSVC 使用 Debug 时，选择对应的 host profile，或在 CMD 中指定构建类型与 CRT。

```cmd
conan install . --no-remote --build=missing -s:h build_type=Debug -s:h compiler.runtime_type=Debug -of ./build
```

macOS 和 Linux 在安装命令中加 `-s:h build_type=Debug` 即可切换到 Debug。动态库在任一安装命令中加 `-o:h "jemalloc/*:shared=True"`。

## CMake 示例

```cmake
cmake_minimum_required(VERSION 3.20)
project(jemalloc_demo LANGUAGES CXX)

find_package(jemalloc 5.4.0 EXACT CONFIG REQUIRED)

add_executable(jemalloc_demo main.cpp)
target_link_libraries(jemalloc_demo PRIVATE jemalloc::jemalloc)
```

```cpp
#include <jemalloc/jemalloc.h>

int main() {
    void* memory = je_malloc(64);
    if (!memory) {
        return 1;
    }
    je_free(memory);
    return 0;
}
```

安装成功后，Windows CMD 使用默认 Visual Studio 生成器配置和构建。

```cmd
cmake --preset conan-default --fresh
cmake --build ./build --config Release
```

构建成功后，加载 Conan 运行环境，再在同一个 CMD 窗口启动程序。Debug 对应的路径和构建参数均为 `Debug`。

```cmd
build\conanrun.bat
build\Release\jemalloc_demo.exe
```

macOS 和 Linux 在默认 Ninja 或 Unix Makefiles 的 Release profile 下使用 Conan 生成的预设。

```sh
cmake --preset conan-release
cmake --build --preset conan-release
. ./build/conanrun.sh
./build/jemalloc_demo
```

使用自定义布局或生成器时，以 `conan install` 输出的预设和目录为准。

## 来源与校验

- 原始归档 `jemalloc-5.4.0.tar.bz2` 为 913,812 字节，上游标签 `5.4.0` 对应提交 `7a34f18502e7b222724097cdcd499b437d189acc`。[官方发行页](https://github.com/jemalloc/jemalloc/releases/tag/5.4.0)
- 官方在发行资产页面公布 SHA-256 `200776fac271093e7c2f21edd6d62657ecd2be578d9328633f2a86bfa6ef4f1d`，没有单独的校验文件。Conan 在导出、安装和解包前校验本地归档，命中二进制缓存时仍会校验。[官方 SHA-256](https://github.com/jemalloc/jemalloc/releases/expanded_assets/5.4.0)
- 源码树无需补丁。打包 Windows 版本时，配方把上游 MSVC 的 `strings.h` 兼容头放进 `include/jemalloc/msvc_compat/`，并调整安装后的 `jemalloc.h` 以相对路径引用该文件。包内的 `licenses/COPYING` 来自官方归档。

## 验证记录

- Windows x64、MSVC 19.52、MSYS2 GNU Make 4.4.1、Conan 2.33.0 和 CMake 4.4.5。Debug、Release 的静态和动态四种组合均从独立的空缓存构建，并用独立 CMake 项目验证分配、释放、可用长度和运行库版本。缓存路径包含空格。本文的 Release 静态与 Debug 动态示例也已编译运行。
- `export_all.bat` 与通过 Git for Windows `sh` 执行的 `export_all.sh` 均导出成功。临时改动工作区、空二进制缓存和已有二进制缓存的归档一个字节时，导出或安装均拒绝继续。恢复原件后安装成功。
- 构建使用 `--no-remote`，并阻止 Conan 的 Python 进程访问网络。系统网络保持连接。Windows x86、Linux 和 macOS 尚未原生验证。
