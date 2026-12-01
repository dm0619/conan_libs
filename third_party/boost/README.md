# Boost 1.92.0

Conan 包引用为 `boost/1.92.0`。配方从 Boost 官方的 CMake 源码归档构建，安装头文件、库和上游 CMake 配置。默认构建静态库，`boost/*:shared=True` 切换到动态库。Conan 按工具链、构建类型和链接方式管理二进制包。

## 准备环境

- 提前安装 Conan 2、CMake、Ninja 和支持 C++17 的编译器。Windows 还需要 MSVC 和 Windows SDK，使用 Visual Studio 2026 生成消费项目时需要 CMake 4.2 或更新版本。部分 Boost 库有更高的语言标准要求，例如 Cobalt 使用 C++20 协程。
- 检查 Conan Home 中的 profile，确保 `compiler.cppstd` 为 `17` 或更高版本。MSVC 的 `compiler.runtime_type` 需要和消费项目的 Debug 或 Release CRT 一致。没有默认 profile 时，可以运行 `conan profile detect` 后检查生成结果。
- Boost 从归档内的源码构建。配方关闭上游测试、Boost.MPI、Boost.Python、MySQL 和 Redis，以及 IOStreams 的 zlib、bzip2、LZMA、Zstd 后端和 Locale 的 ICU、Iconv 后端。Stacktrace 的 libbacktrace 后端也关闭。Asio 或 Beast 的 TLS 功能需要由消费项目另外提供 OpenSSL。Boost 包本身无额外 Conan 依赖。

## 导出和安装

原始归档约 103 MiB，通过 Git LFS 分发。首次使用 Git LFS 时运行 `git lfs install`。如果检出后只得到 LFS 指针，联网时在依赖仓库根目录运行 `git lfs pull`。取得完整文件后，导出与安装均使用本地归档。

在依赖库仓库根目录的 Windows CMD 中运行导出脚本。

```cmd
export_all.bat
```

在 macOS 或 Linux 上运行对应的导出脚本。

```sh
sh ./export_all.sh
```

导出成功后，进入你的 C++ 项目目录，并将以下条目合并到 `conanfile.txt`。

```ini
[requires]
boost/1.92.0

[generators]
CMakeToolchain
VirtualRunEnv
```

使用 `conanfile.py` 的项目可以在类中加入 `requires = "boost/1.92.0"` 和 `generators = "CMakeToolchain", "VirtualRunEnv"`，并声明 `os`、`arch`、`compiler`、`build_type` 设置。项目已有 `CMakeDeps` 时可以继续使用它处理其他依赖，Boost 使用包内的原生 CMake 配置。

默认 profile 使用 Release 时，可以在 Windows CMD 中安装 Release 静态库。

```cmd
conan install . --no-remote --build=missing -s:h compiler.cppstd=17 -of ./build
```

下面的命令安装 MSVC Debug 静态库。也可以选用已设置相同参数的 Debug profile。

```cmd
conan install . --no-remote --build=missing -s:h compiler.cppstd=17 -s:h build_type=Debug -s:h compiler.runtime_type=Debug -of ./build
```

macOS 和 Linux 同样使用 `conan install . --no-remote --build=missing -s:h compiler.cppstd=17 -of ./build`。切换到 Debug 时加上 `-s:h build_type=Debug`。需要动态库时，在任一安装命令中加入 `-o:h "boost/*:shared=True"`。如果 profile 已设置项目所需的 C++ 标准，可以省略 `-s:h compiler.cppstd=17`。

## CMake 示例

```cmake
cmake_minimum_required(VERSION 3.20)
project(boost_demo LANGUAGES CXX)

find_package(Boost 1.92.0 EXACT CONFIG REQUIRED COMPONENTS filesystem mp11)

add_executable(boost_demo main.cpp)
target_compile_features(boost_demo PRIVATE cxx_std_17)
target_link_libraries(boost_demo PRIVATE Boost::filesystem Boost::mp11)
```

```cpp
#include <boost/filesystem.hpp>
#include <boost/mp11.hpp>
#include <iostream>

int main() {
    static_assert(boost::mp11::mp_size<boost::mp11::mp_list<int, double>>::value == 2);
    std::cout << boost::filesystem::current_path() << '\n';
}
```

Windows CMD 使用默认 Visual Studio 生成器时，安装成功后先配置再构建。

```cmd
cmake --preset conan-default --fresh
cmake --build ./build --config Release
```

构建成功后，在同一个 CMD 窗口加载运行环境并启动程序。

```cmd
build\conanrun.bat
build\Release\boost_demo.exe
```

Debug 对应的构建参数和程序目录均为 `Debug`。`conanrun.bat` 为动态构建加载 Boost DLL 的路径。

macOS 或 Linux 使用 Ninja 或 Unix Makefiles 时，Release 对应 `conan-release` 预设。

```sh
cmake --preset conan-release
cmake --build --preset conan-release
. ./build/conanrun.sh
./build/boost_demo
```

Debug 对应 `conan-debug`。已有自定义生成器、布局或预设的项目，以 `conan install` 输出的预设和目录为准。

## 来源与校验

- 上游标签为 `boost-1.92.0`，对应提交 `afdfa32505af73e3d208144b3f623f0096cb62b6`。归档使用 `boost-1.92.0-cmake.tar.xz`，保留原始文件名、格式和字节。没有应用上游源码补丁。[Boost 官方发布资产](https://github.com/boostorg/boost/releases/tag/boost-1.92.0)
- 原样保存官方校验文件 `boost-1.92.0-cmake.tar.xz.txt`。导出、安装和解包均用 `conandata.yml` 中的固定 SHA-256 校验，命中二进制缓存时也会检查。[官方 SHA-256 文件](https://github.com/boostorg/boost/releases/download/boost-1.92.0/boost-1.92.0-cmake.tar.xz.txt)
- Conan 包带有上游 `LICENSE_1_0.txt`，许可证为 Boost Software License 1.0。

## 验证记录

- Windows x64 的 MSVC 19.52、Windows SDK 10.0.26100.0、CMake 4.4.5、Ninja 1.13.2、Conan 2.33.0。Debug 和 Release 的静态、动态四种组合均在独立 Conan 缓存中构建，并通过 `Boost::filesystem`、`Boost::mp11` 消费测试和本文的 CMake 示例。静态 Debug 还通过了 Boost.Serialization 二进制归档往返测试。
- Windows CMD 和 Git `sh` 下的两个批量导出脚本均通过。临时篡改工作区归档或缓存归档一个字节时，导出和安装均拒绝继续。四个构建配置都验证了已有二进制包时的归档校验，恢复原件后可继续安装。
- 测试使用 `--no-remote` 并阻止 Conan 的 Python 进程访问网络。系统网络保持连接。macOS 和 Linux 尚未做原生编译验证。
