# Windows x64 的 MSYS2 构建工具

`msys2-build-tools/2026.11.20` 为 jemalloc 的 Windows 构建提供 Bash、GNU Make 和用于比较生成文件的 `diff`、`cmp`。构建机使用 MSVC、Windows SDK 和 Windows 自带的 `tar.exe`。

在依赖仓库根目录运行 `export_all.bat`。随后在消费项目执行常规的 `conan install` 命令，Conan 会为 jemalloc 解包工具、设置 Bash 路径，并将命令加入该依赖的构建环境。工具包可以在 Debug 和 Release 构建之间复用。

## 分发与校验

- `upstream/` 包含 MSYS2 2026-11-20 x86_64 基础归档及其官方 SHA-256 文件。[MSYS2 发行页](https://github.com/msys2/msys2-installer/releases/tag/2026-11-20)
- GNU Make 4.4.1-3 和 diffutils 3.12-1 使用 MSYS2 发布的原始软件包。版本、下载地址和官方 SHA-256 记录在 [conandata.yml](conandata.yml)。[Make 软件包](https://packages.msys2.org/packages/make) · [diffutils 软件包](https://packages.msys2.org/packages/diffutils)
- 归档通过 Git LFS 分发，离线导出前需取得实际文件。配方在导出、安装校验和解包前比对摘要。它保留各组件附带的许可文件，位于工具包的 `msys64/usr/share/licenses/`。

## 验证记录

Windows x64、MSVC、Conan 2.33.0 下，从空 Conan 缓存导出配方后，用默认 profile 和 `--no-remote --build=missing -s build_type=Debug` 构建了 jemalloc 5.4.0 静态库。独立 CMake 程序链接该库，调用 `je_malloc`、`je_malloc_usable_size` 和 `je_free` 后正常退出。

在临时副本中篡改归档时，导出、首次安装和已有工具二进制包时的安装均因 SHA-256 不匹配而失败。恢复原件后可再次从缓存安装。
