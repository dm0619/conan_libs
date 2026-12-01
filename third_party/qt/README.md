# Qt 6.12.0

Conan 包引用为 `qt/6.12.0`。配方从 Qt 官方完整源码归档的顶层构建 Windows x64/MSVC 动态 SDK，Debug 和 Release 分别打包。归档包含 44 个 Qt 模块目录，包括 Qt Base、Qt Quick/QML、SVG、Multimedia、Quick 3D 和 Qt Tools。Qt 的构建系统根据目标平台和已安装的开发工具启用功能。Qt Wayland 的源码包含在归档里，上游仅在支持它的平台构建该模块。

Qt WebEngine 和 Qt PDF 自 Qt 6.12 起按独立版本发布。本次收录范围为 Qt 6.12.0 Framework 官方完整归档。[Qt 官方发布说明](https://www.qt.io/blog/new-release-cadence-for-qt-webengine-and-qt-pdf)

使用归档内附的 zlib、PCRE2、FreeType、HarfBuzz、JPEG、PNG 和 SQLite 等源码。Qt Network 的 TLS 使用 Windows Schannel，Qt SQL 提供 SQLite 驱动。配方关闭 Qt 构建下载、上游测试、示例和文档构建，使用未经修改的上游归档。

## 环境

- 在 Windows CMD 中操作。准备 Conan 2、Windows SDK、MSVC x64、Python 3、Ninja 和 CMake 3.25 或更新版本。确保 `conan`、`cmake`、`ninja`、`python` 在 `PATH` 里。使用 Visual Studio 2026 生成消费项目时，使用 CMake 4.2 或更新版本。[Qt Windows 构建要求](https://doc.qt.io/qt-6.12/windows-building.html)
- 使用 Conan Home 中的 profile。没有默认 profile 时运行 `conan profile detect`。检查 `os=Windows`、`arch=x86_64`、`compiler=msvc`、`compiler.runtime=dynamic`，并使用 C++17 或更高版本。MSVC 的 `compiler.runtime_type` 要和 `build_type` 一致，Release 对应 `/MD`，Debug 对应 `/MDd`。
- Qt 建议 Windows 的源码和构建目录路径尽量短且避免空格。Qt 在 Conan 缓存内解包和编译，可以给 Conan Home 使用较短路径。[Qt Windows 源码构建说明](https://doc.qt.io/qt-6.12/windows-building.html)

完整归档包含各模块的源码。Windows SDK 中的具体功能由 Qt 的配置检查决定。FFmpeg 后端、WebView2 插件、Protobuf 代码生成器和 QDoc 分别依赖本机的 FFmpeg SDK、WebView2 SDK、Protobuf 工具和 Clang SDK。Qt OpenAPI 的上游生成器会调用 Maven 解析依赖，本配方关闭该生成器的发现以保持离线流程，归档仍保留 Qt OpenAPI 源码。[Qt Multimedia 构建说明](https://doc.qt.io/qt-6.12/qtmultimedia-building-from-source.html) · [Windows 构建依赖](https://doc.qt.io/qt-6.12/windows-building.html)

## 导出和安装

完整归档约 423 MiB，仓库使用 Git LFS 保存该文件。首次使用 Git LFS 时先运行 `git lfs install`。若检出后只得到 LFS 指针，在有网络时于仓库根目录运行 `git lfs pull`。归档到位后，后续 Conan 导出和安装都读取本机文件。

在离线依赖仓库根目录执行导出。

```cmd
export_all.bat
```

导出成功后，进入你的 C++ 项目目录。把下列条目合并到 `conanfile.txt`。

```ini
[requires]
qt/6.12.0

[generators]
CMakeToolchain
VirtualRunEnv
```

此前导出过 Qt Base 配方时，重新运行 `export_all.bat` 取得完整包的配方修订。使用 Conan 锁文件的项目还需更新文件中锁定的 Qt 配方修订。

使用 `conanfile.py` 的项目可以在现有配方中加入 `requires = "qt/6.12.0"` 和 `generators = "CMakeToolchain", "VirtualRunEnv"`，并声明 `os`、`arch`、`compiler`、`build_type` 设置。项目已有 `CMakeDeps` 时可以继续使用它来处理其他依赖。Qt 使用包内上游 CMake 配置。

默认 profile 为 Release 时，安装命令如下。profile 已指定项目所需的 C++17 或更高版本时，可以省略 `-s:h compiler.cppstd=17`。

```cmd
conan install . --no-remote --build=missing -s:h compiler.cppstd=17 -of ./build
```

需要 Debug 时，使用下面的安装命令。项目有自己的 Debug profile 时，可以通过 `-pr:h` 选择它，并使用 profile 中匹配的设置。

```cmd
conan install . --no-remote --build=missing -s:h build_type=Debug -s:h compiler.runtime_type=Debug -s:h compiler.cppstd=17 -of ./build
```

## CMake 最小示例

项目中的 `CMakeLists.txt`。

```cmake
cmake_minimum_required(VERSION 3.25)
project(qt_demo LANGUAGES CXX)

find_package(Qt6 6.12.0 EXACT CONFIG REQUIRED COMPONENTS Core Gui Widgets Network)
qt_standard_project_setup()
qt_add_executable(qt_demo main.cpp)
target_compile_features(qt_demo PRIVATE cxx_std_17)
target_link_libraries(qt_demo PRIVATE Qt6::Core Qt6::Gui Qt6::Widgets Qt6::Network)
```

项目中的 `main.cpp`。

```cpp
#include <QApplication>
#include <QHostAddress>
#include <QLabel>

int main(int argc, char *argv[]) {
    QApplication app(argc, argv);
    QLabel label(QHostAddress(QHostAddress::LocalHost).toString());
    label.show();
    return app.exec();
}
```

安装成功后，使用 Visual Studio 的 Conan 默认 preset 配置和构建示例。切换 Conan 安装配置后，`--fresh` 会重新生成 CMake 缓存并查找对应的 Qt。

```cmd
cmake --preset conan-default --fresh
cmake --build ./build --config Release
```

构建成功后，在同一个 CMD 窗口加载 Conan 运行环境，再运行程序。Debug 配置中的构建参数和程序目录均使用 `Debug`。

```cmd
build\conanrun.bat
build\Release\qt_demo.exe
```

这些命令适用于上面的最小配方。项目已有自定义布局或 preset 时，使用本次 `conan install` 输出的 preset、构建目录和运行环境脚本。

使用其他 Qt 模块时，在 `find_package` 的 `COMPONENTS` 中加入所需模块，并链接对应的 `Qt6::` 目标。例如 Qt Quick 使用 `Quick` 和 `Qt6::Quick`，Qt SVG 使用 `Svg` 和 `Qt6::Svg`，Qt Multimedia 使用 `Multimedia` 和 `Qt6::Multimedia`。

## 源码和校验

- 上游标签 `v6.12.0`，完整归档内 `.tag` 对应提交 `ef25002ed292b132d1ed3246bfcee1d24a9cd966`。[Qt 发布公告](https://www.qt.io/blog/qt-6.12-released)
- `upstream/qt-everywhere-src-6.12.0.tar.xz` 保留官方格式、文件名和字节，大小为 443,394,020 字节，SHA-256 为 `98ff4f44bac6ec3e1e62ee2a4316ae0e3d15badb015d753cc0268a20db52f165`。[官方归档与 SHA-256](https://download.qt.io/archive/qt/6.12/6.12.0/single/qt-everywhere-src-6.12.0.tar.xz.mirrorlist)
- `upstream/6.12.0/full/md5sums.txt` 原样保存官方发行校验清单。每次导出、安装和解包使用 `conandata.yml` 中固定的 SHA-256 校验本地文件，包括命中已构建的包时。[官方发行校验清单](https://download.qt.io/archive/qt/6.12/6.12.0/single/md5sums.txt)
- 上游源码归档保留根目录及各模块的 `LICENSES/` 和 SPDX 标识，安装包将许可证文本放在 `licenses/`。

## 验证记录

- Windows 11 x64、MSVC 19.52、Windows SDK 10.0.26100.0、Conan 2.34.0、CMake 4.4.5、Ninja 1.13.2。
- 批量导出在 Windows CMD 和 Git `sh` 下均已通过。临时改动工作区或缓存中的原始归档一个字节时，导出和安装分别因 SHA-256 不匹配而失败。只有 Git LFS 指针时，导出会提示取回原始归档。
- Debug 和 Release 均从完整归档编译并打包。验证从各自的空 Conan 缓存开始，修正可选的 `config.opt` 安装配置后复用了编译产物。两个配置均通过独立项目编译和运行测试，覆盖 Core、Gui、Widgets、Network、QML、Qt Quick、SVG、Multimedia、`moc`、`rcc` 和 Windows、offscreen 平台插件。
- Debug 和 Release 命中二进制缓存时，损坏的原始归档也会阻止安装，恢复原件后可正常使用。测试通过 `--no-remote` 执行，系统网络保持连接。
