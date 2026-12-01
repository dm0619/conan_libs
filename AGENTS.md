# Conan 第三方依赖仓库

本仓库用 Git 分发第三方库的源码和 Conan 2 配方。目标是让同事检出指定提交后，使用约定的工具链从本地源码构建依赖，并在自己的 CMake 项目中使用。

## 收录一个库

- 按用户给出的库名、版本和构建选项打包。在该库的使用说明中记录实际采用的上游版本、官方来源、补丁和默认选项。保留上游许可证。
- 用户指定“最新版”时，从上游官方发布页核实最新稳定版，记录标签、对应提交、具体归档的下载链接和 SHA-256 来源。
- 将配方放在 `third_party/<库名>/conanfile.py`。相邻的 `upstream/` 保存官方网站提供的原始发行压缩包，保留下载时的文件名、压缩格式和每一个字节。官网提供 ZIP 就可以直接收录该 ZIP，提供多种格式时选定其中一种。勿用本地重压缩包或解包目录替代。解压和应用补丁在构建目录中进行。
- 在 `conanfile.py` 旁的 `conandata.yml` 中按 `sources."<版本>"` 记录已收录版本的归档文件名、官方 URL 和固定 SHA-256。有官方校验文件时，同时记录下载链接并在 `upstream/` 原样保存。若上游未公布 SHA-256，注明摘要取自官方链接的原始下载，记录独立复核来源或重新下载比对的结果。安装时使用已固定的预期值，勿从待安装归档动态生成基准。
- 构建逻辑适用时，同一个库的多个版本共用一份配方。以 `self.version` 选择元数据，`conan export --version=<版本>` 只校验和导出该版本所需的归档与校验文件。若提供默认版本，用 `set_version()` 读取元数据中的默认值并让命令行的版本优先。新增版本时用各自的包引用验证安装。
- 获取上游源码是维护者更新仓库时的操作。安装流程使用检出目录内的归档，`conandata.yml` 中的 URL 记录来源，不作为安装时的下载地址。导出和安装均使用 `--no-remote`，离线流程不得依赖 ConanCenter 或其他远程包仓库。检查上游子模块、CMake 的 `FetchContent` 以及可选测试或示例引入的下载。配方中声明所需的传递依赖，并注明哪些构建工具由本机预装、哪些由仓库提供。
- Git 跟踪源码、配方、必要补丁和使用说明。根目录的 `examples/` 和 `profiles/` 用于本机验证，与 Conan 缓存、构建目录和编译产物一起留在 Git 之外。提交的使用说明应能配合 Conan Home 中的 profile 独立使用。
- Qt 6.12.0 使用官方 `single/` 下的完整源码归档，构建从归档根目录配置。归档使用路径专用的 Git LFS 规则，离线导出前需取得真实文件。Qt WebEngine 和 Qt PDF 自 Qt 6.12 起为独立发行，本次 Qt Framework 的范围以官方完整归档为准。

## 安装、使用与验证

- Windows 上运行 `export_all.bat`，macOS 和 Linux 上运行 `sh ./export_all.sh`，一次导出全部库和版本。两种入口相对于自身位置查找 `third_party/`，从各库的 `conandata.yml` 读取版本，遇到导出错误立即停止并返回非零退出码。新增库或版本后，用导出脚本验证。
- 根目录 `README.md` 维护面向使用者的离线流程，覆盖各平台的导出入口、`conanfile.txt`、`conanfile.py`、CMake 接入和工具链前提。先用导出脚本或 `conan export` 导出配方与源码，再到消费项目运行 `conan install . --no-remote --build=missing -of ./build`。默认使用 Conan Home 中的 profile。给每个库提供对应的包引用和用法。
- Windows 使用文档以 CMD 为环境，提供可逐条执行的简短命令，用文字说明每步成功后再继续。
- 配方导出时核验工作区压缩包。每次安装都核验实际使用的缓存压缩包，包括二进制缓存命中。解压前再次比对摘要。文件缺失或校验失败时终止操作。常规安装命令使用 Conan 自带参数。Eigen 配方通过 `export()` 将压缩包放入配方缓存，供 `validate()` 读取。
- 给出可复制的最小 CMake 消费示例，包括项目所需的 Conan 生成器、CMake 配置与构建命令，以及准确的 `find_package(...)` 和 `target_link_libraries(...)` 目标名。
- 随包提供上游原生 CMake 配置时，保留上游导出的目标和工具，并用独立项目验证 Conan 能找到这些配置。Qt 消费测试覆盖 `moc`、`rcc`、模块链接、平台插件以及 QML 模块生成和加载。Qt 的构建配置、支持的模块与平台记录在包的使用说明中。
- 用新的临时 `CONAN_HOME` 验证首次安装，保留开发者已有缓存。验证内容包括导出源码、构建依赖，以及从独立消费项目编译并链接一个调用该库公开 API 的程序。环境支持时运行该程序。
- 在临时副本中分别改动工作区和缓存里的归档一个字节，验证导出会拒绝损坏的工作区归档，安装会拒绝损坏的缓存归档，包括缓存命中时。恢复原件后重新安装。勿在维护者的工作区或日常缓存中做损坏测试。
- `--no-remote` 只限制 Conan 的远程仓库访问。记录实际验证的平台、配置和结果；只有实际隔离网络并完成测试后，才将结果写为“已验证断网构建”。
- 验证产物集中在仓库忽略的 `build/` 下。验证结束并记录结果后，清理本次生成的临时缓存、日志和构建产物，保留日常 Conan 缓存和待提交文件。

## LLVM 与 Clang SDK 首版范围

- 固定上游版本 `23.1.6`，使用官方完整源码归档 `llvm-project-23.1.6.src.tar.xz`。LLVM 和 Clang 从该归档一起构建，作为同一套 Conan SDK 交付。按本仓库的原始归档与 SHA-256 规则维护。
- LLVM 和 Clang SDK 默认使用静态链接，Conan 按 Release、Debug 和链接方式分别管理包。MSVC 的 `compiler.runtime_type` 与 `build_type` 匹配，`compiler.runtime` 由消费项目的 profile 决定。支持嵌入式 Clang 将 C++ 源码编译为 LLVM IR，以及 LLVM JIT 执行。CMake 消费方式保留上游的 `find_package(LLVM CONFIG REQUIRED)` 和 `find_package(Clang CONFIG REQUIRED)`。
- 动态构建需要分别验收 Debug 和 Release。采用上游的 `LLVM` 和 `clang-cpp` 共享库目标，消费测试应实际链接两者并执行同一个 JIT 验收。LLVM 23.1.6 的 Windows Clang C++ DLL 导出不完整，Windows profile 应在解析阶段报告该限制。
- 首版原生平台矩阵为 Windows x64 + MSVC、macOS arm64 + Apple Clang、Linux x86_64 + GCC。各自启用本机代码生成后端，首版按本机 JIT 场景验证。
- 在各目标平台用空 Conan 缓存验证离线构建和安装。用独立 CMake 消费项目链接 LLVM 和 Clang C++ API，先将一段 C++ 编译为 LLVM IR，再用 ORC JIT 调用其中的函数并断言结果。记录实际完成验证的平台和工具链。

## 维护约定

每个阶段由智能体完成本地文件修改、验证并报告结果。用户确认该阶段完成后，亲自暂存改动、提交并同步到 Git 远程仓库。

用户反馈形成可复用的规则时，更新本文件。单个库的依赖、特殊参数和平台限制写入该库的使用说明。
