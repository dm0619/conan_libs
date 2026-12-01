# LLVM 与 Clang C++ SDK

Conan 包引用为 `llvm-sdk/23.1.6`。LLVM 和 Clang 用同一份上游源码构建。SDK 包含开发头文件、上游 CMake 配置和 Clang 的内置资源头文件，默认使用 Release 或 Debug 静态 C++ 组件库。macOS 和 Linux 还可选择上游的 `LLVM` 和 `clang-cpp` 共享库。

| 平台 | 工具链 | LLVM 代码生成后端 |
| --- | --- | --- |
| Windows x64 | MSVC、Windows SDK | X86 |
| macOS arm64 | Apple Clang、macOS SDK | AArch64 |
| Linux x86_64 | GCC、系统 C/C++ 开发环境 | X86 |

需要提前安装 Conan 2、CMake 3.20 或更新版本、Ninja 和 Python 3。Ninja 应在 `PATH` 中。Windows 用 Visual Studio 2026 构建消费项目时，CMake 需要 4.2 或更新版本。编译静态 SDK 仍须匹配消费项目的工具链和运行库设置。首次构建需要较多时间和磁盘空间，可用 Conan 的 `tools.build:jobs` 配置减少并发编译数量。Windows 上如果编译器报路径过长，可以使用路径较短的 `CONAN_HOME`。

## 安装

从依赖仓库根目录导出。Windows 在 CMD 中运行 `export_all.bat`，macOS 和 Linux 运行 `sh ./export_all.sh`。如果只需要导出 SDK，也可在任一平台执行以下命令。

```text
conan export ./third_party/llvm-sdk --version=23.1.6 --no-remote
```

在消费项目的 `conanfile.txt` 中加入以下条目。已有同名段落时，将条目添加到对应段落。

```ini
[requires]
llvm-sdk/23.1.6

[generators]
CMakeToolchain
```

使用 `conanfile.py` 时，在项目配方中声明 `self.requires("llvm-sdk/23.1.6")` 或等效的 `requires`，并生成 `CMakeToolchain`。项目可同时用 `CMakeDeps` 处理其他依赖。

导出成功后，在项目根目录安装。下例使用 Conan Home 的默认 profile，并将目标配置设为 Release 和 C++17。如果已有对应 profile，可以用它提供这两个设置。项目用 C++20 或更高版本时，填入项目所用的标准。

```text
conan install . --no-remote --build=missing -s:h build_type=Release -s:h compiler.cppstd=17 -of ./build
```

Windows + MSVC 项目使用 Debug 时，在 CMD 中执行：

```cmd
conan install . --no-remote --build=missing -s:h build_type=Debug -s:h compiler.runtime_type=Debug -s:h compiler.cppstd=17 -of ./build-debug
```

使用 Conan 为 `build-debug` 生成的 CMake 工具链，再以 Debug 配置编译项目。MSVC 运行库由 profile 选择，`compiler.runtime=dynamic` 使用 `/MDd`，`compiler.runtime=static` 使用 `/MTd`。项目和依赖应使用一致的运行库。使用 CMake 3.25 或更新版本时，MSVC Debug 构建把调试符号嵌入静态库。

在 macOS 或 Linux 上，安装动态 SDK 时指定 `-o "llvm-sdk/*:shared=True"`。下面以 Release 为例，Debug 使用 `-s:h build_type=Debug` 和单独的输出目录。

```sh
conan install . --no-remote --build=missing -s:h build_type=Release -s:h compiler.cppstd=17 -o 'llvm-sdk/*:shared=True' -of ./build-shared
```

Windows MSVC 下，LLVM 23.1.6 的部分 Clang C++ 接口缺少 DLL 导出标注。配方会拒绝 Windows 的 `shared=True`，以免产出无法链接这些接口的 SDK。[LLVM 上游跟踪](https://github.com/llvm/llvm-project/issues/238871)

## 接入 CMake

用 Conan 生成的工具链文件或 preset 配置项目。在 `CMakeLists.txt` 中加入以下配置，将 `my_app` 换成你的目标。项目启用 C++。若项目用到 LLVM 的其他组件，将它们加入 `llvm_map_components_to_libnames`。

```cmake
find_package(LLVM 23.1.6 EXACT CONFIG REQUIRED)
find_package(Clang CONFIG REQUIRED)

llvm_map_components_to_libnames(llvm_libraries Core OrcJIT native)
separate_arguments(llvm_definitions NATIVE_COMMAND "${LLVM_DEFINITIONS}")

target_compile_features(my_app PRIVATE cxx_std_17)
target_compile_options(my_app PRIVATE ${llvm_definitions})
target_include_directories(my_app SYSTEM PRIVATE ${LLVM_INCLUDE_DIRS} ${CLANG_INCLUDE_DIRS})
target_link_libraries(my_app PRIVATE clangTooling clangCodeGen ${llvm_libraries})
```

使用动态 SDK 时，链接行改为 `target_link_libraries(my_app PRIVATE LLVM clang-cpp)`。运行时使用 Conan 生成的运行环境或让系统加载器找到两份共享库。

嵌入式 Clang 可用 `-resource-dir` 指向 `${LLVM_LIBRARY_DIR}/clang/${LLVM_VERSION_MAJOR}`，从包中加载内置头文件。编译使用 `<vector>` 等标准库头文件的源码时，还应给嵌入式 Clang 提供目标平台的 C++ 标准库和 SDK 搜索路径。首版面向进程内、本机架构的 ORC JIT。

## 验收

从依赖仓库根目录执行以下命令，构建 SDK 并运行独立的 CMake 消费测试。

```text
conan create ./third_party/llvm-sdk --version=23.1.6 --no-remote --build=missing -s:h build_type=Release -s:h compiler.cppstd=17
```

验收 Windows + MSVC 的 Debug SDK 时，将构建类型和运行库类型都设为 Debug。

```cmd
conan create ./third_party/llvm-sdk --version=23.1.6 --no-remote --build=missing -s:h build_type=Debug -s:h compiler.runtime_type=Debug -s:h compiler.cppstd=17
```

[test_package](test_package/) 使用 Clang C++ API 将带模板和内置头文件的 C++ 代码编译成 LLVM IR，校验模块，然后用 ORC LLJIT 执行生成的函数。预期输出为 `Clang C++ -> LLVM IR -> ORC JIT: 42`。

在 macOS 和 Linux 原生环境中，验证动态 SDK 时，在 `conan create` 命令加上 `-o "llvm-sdk/*:shared=True"`，按所需的两种构建类型分别执行。验收项目会检查两个 CMake 导入目标均为共享库，并直接链接和运行。

- Windows x64 已用 MSVC 19.52、Conan 2.34.0、CMake 4.4.5 和 Ninja 1.13.2 从源码构建、打包并运行验收程序。构建使用新建的 Conan 缓存、`--no-remote`，并阻断了 Conan 进程的网络访问。
- Windows x64 的静态 Release 和 Debug 均通过 JIT 验收。Debug 使用 `/MDd`，调试信息以 `/Z7` 嵌入静态库，已安装的 `.lib` 合计约 11.3 GiB。
- Windows x64 的 Debug 和 Release 动态构建均受 Clang C++ 导出限制。用实际构建的对象文件测试 CMake 自动导出时，MSVC 链接器在两种配置下都报 `LNK1189`。Release 生成了 82,119 个具名导出，Debug 生成了 401,047 个，均超过 65,535 上限。
- macOS arm64 + Apple Clang 和 Linux x86_64 + GCC 的动态 Debug、Release 均通过 Conan 依赖图解析。原生构建、链接与运行待验收。

## 源码与校验

- 官方原始归档和签名位于 `upstream/`。归档对应 LLVM 标签提交 `5b10d2d74929eae78912771222c9855af97496f4`，SHA-256 为 `d3b86ab29cfb4445a6652e5c2642ccc75e04e38084dde3701d323320f35a31da`。收录时也用 LLVM 发布公钥验证了归档的 GPG 签名。[官方发行附件](https://github.com/llvm/llvm-project/releases/expanded_assets/llvmorg-23.1.6) · [LLVM 发布公钥](https://releases.llvm.org/release-keys.asc)
- 配方在导出、安装和解压前按 [conandata.yml](conandata.yml) 校验归档与签名文件的 SHA-256。安装和构建都读取本地文件。归档中保留上游许可证，SDK 包也安装 LLVM 与 Clang 的许可证。
- 首版启用 LLVM RTTI。构建使用本机平台 SDK 和系统库，关闭可选压缩、XML、网络组件以及 OCaml 绑定。SDK 交付范围是 LLVM 与 Clang 的 C++ 开发接口和内置头文件。
