# 本地开发环境准备（Windows）

> 适用：工程软件过程质量 2026 课程设计 · 第 08 组（梁桥受力分析）。
> 目的：让每位成员在自己的电脑上把仓库与 FastCAE 二次开发环境跑起来。
> 已在组长机器验证的组合：**Qt 5.14.2 msvc2017_64 + VS 2022 Build Tools（MSVC 14.44）+ Windows SDK 10.0.26100.0 + FastCAE 源码（FITK 生态版）**。

## 0. 每个人需要装什么

| 成员 | 必须准备 | 说明 |
|---|---|---|
| 全员（王鹏博、马法镇、黄训涛、王嘉程、杨喆） | Git for Windows、Python 3.9+、已被邀请进 GitHub 仓库 | 跑 `solve.py` 与测试只需 Python 标准库 |
| 王鹏博（组长）、马法镇（界面）、王嘉程（后处理） | 另外安装 Qt 5.14.2、VS Build Tools、FastCAE 源码与子模块 | 需要编译 `AppBeamBridge`，见第 2~4 节 |
| 黄训涛（求解）、杨喆（测试） | 无需 Qt / VS / FastCAE 源码 | 只用 Python 开发与测试，可直接开工 |

磁盘预留：Qt 约 0.6 GB；FastCAE 源码与子模块约 3 GB；全部建议预留 **10 GB 以上**。

## 1. 基础软件与仓库自检（全员）

1. 安装 Git for Windows（自带 Git Bash 与凭据管理器）和 Python 3.9+（安装时勾选 Add to PATH）。
2. 配置 Git 身份（详见 `docs/collaboration_guide.md` 第五章）：

   ```bat
   git config --global user.name "你的姓名"
   git config --global user.email "你的GitHub已验证邮箱或noreply邮箱"
   git config --global core.autocrlf true
   git config --global core.longpaths true
   ```

3. 克隆仓库并跑通自检：

   ```bat
   git clone https://github.com/wpb0589/spq-course-design-2026.git
   cd spq-course-design-2026
   python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json
   python -m unittest discover -s tests
   ```

   第一条退出码为 0 且生成 `out/res.json`；第二条显示 `OK`（11 个用例）。

## 2. 安装 Qt 5.14.2（仅需编译 App 的成员）

FastCAE 界面基于 Qt 5 Widgets，必须用 **Qt 5.14.2 的 `msvc2017_64` 套件**，不要用 Qt 6 或 MinGW 套件。用 `aqtinstall` 安装到 `C:\Qt`（与示例脚本里的路径一致）：

```bat
python -m pip install aqtinstall
python -m aqt list-qt windows desktop --arch 5.14.2
python -m aqt install-qt windows desktop 5.14.2 win64_msvc2017_64 -O C:\Qt
C:\Qt\5.14.2\msvc2017_64\bin\qmake.exe -v
```

期望输出包含：

```text
QMake version 3.1
Using Qt version 5.14.2 in C:/Qt/5.14.2/msvc2017_64/lib
```

所需库应齐全：`Qt5Core`、`Qt5Gui`、`Qt5Widgets`、`Qt5Network`、`Qt5PrintSupport`、`Qt5Svg`、`Qt5OpenGL`、`Qt5Xml`、`Qt5Sql`，以及 `QT += designer` 用到的 `Qt5Designer`、`Qt5UiTools`。若缺少 Designer 相关库，再补装 qttools 模块：

```bat
python -m aqt install-qt windows desktop 5.14.2 win64_msvc2017_64 -O C:\Qt -m qttools
```

## 3. 安装 Visual Studio Build Tools（仅需编译 App 的成员）

用 Visual Studio Installer 安装 **Visual Studio Build Tools 2022**，在“工作负载”里勾选 **使用 C++ 的桌面开发**，并确认已包含：

- MSVC v143（VS 2022 C++ x64/x86 生成工具，本机验证为 14.44）；
- Windows SDK（本机验证为 10.0.26100.0）。

示例脚本 `Create_Radioss_Sln.bat` 里原来写死的是 VS 2017 的 `vcvarsall.bat` 与 SDK `10.0.17763.0`，本机没有，需要改成自己的路径，例如：

```bat
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" x64
```

若 `nmake` 报找不到 `rc.exe`，把 Windows SDK 工具目录加进 PATH：

```bat
set "PATH=C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64;%PATH%"
```

验证：命令行执行 `cl` 能打印 MSVC 版本，`rc.exe` 可调用。

## 4. 获取 FastCAE 源码并拉取子模块

源码目录统一约定为 `D:\FastCAE\FastCAECodeBase`（可向组长拷压缩包，或按课程群给的地址克隆到该目录）。它是索引仓库，`FITK_Kernel`、`FITK_Interface`、`FITK_Component`、`FITK_Apps` 下的子模块目录需要单独拉取：

```bat
git config --global core.longpaths true
cd /d D:\FastCAE\FastCAECodeBase
set GIT_LFS_SKIP_SMUDGE=1
git submodule update --init --depth 1
```

要点：

- **不要使用 `InitSubmodules.bat`**：它会额外 `git pull origin master` 把子模块移到各自主干最新提交，并停在等待按键的位置，可能和主仓库固定的提交不一致。上面的命令只拉一级、只拉固定提交。
- `GIT_LFS_SKIP_SMUDGE=1` 跳过 LFS 大文件实质下载（如 App 里几百 MB 的 `Win64.zip`），否则会极慢；内核与接口的头文件、源码不受影响。
- 若个别子模块报 `--depth 1` 失败，去掉 `--depth 1` 重试。
- 拉取完成后检查：`git submodule status` 每行行首不再有 `-`；`FITK_Kernel/*`、`FITK_Interface/*`、`FITK_Component/*`、`FITK_Apps/*` 共 50 个目录非空。
- 若某目录有 `.git` 但工作区为空，执行 `git -C 该目录 reset --hard HEAD` 重新检出。

示例 App `APPRadioss` 还有 34 个嵌套子模块（建 `AppBeamBridge` 需要它的工程结构）：

```bat
cd /d D:\FastCAE\FastCAECodeBase\FITK_Apps\APPRadioss
set GIT_LFS_SKIP_SMUDGE=1
git submodule update --init --depth 1
```

## 5. 验证环境：运行预编译版并生成示例解决方案

**最快验证**：直接运行预编译应用（自带 Qt 等 DLL，无需安装 Qt）：

```bat
D:\FastCAE\FastCAECodeBase\可执行程序\AppRadioss-v1.6\AppRadioss\AppRadioss.exe
```

**生成示例解决方案**（作为新建 `AppBeamBridge` 的模板参照）：

```bat
cd /d D:\FastCAE\FastCAECodeBase\FITK_Apps\APPRadioss
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" x64
set "PATH=C:\Qt\5.14.2\msvc2017_64\bin;%PATH%"
qmake -r -tp vc APPRadioss.pro
```

成功后会在当前目录生成 `APPRadioss.sln` 与约 42 个 `.vcxproj`。建议在单独的影子目录生成，避免污染源码树：

```bat
mkdir D:\FastCAE\build_approadioss
cd /d D:\FastCAE\build_approadioss
C:\Qt\5.14.2\msvc2017_64\bin\qmake.exe -r -tp vc D:\FastCAE\FastCAECodeBase\FITK_Apps\APPRadioss\APPRadioss.pro
```

构建单个工程（以 `FITKCore` 为例，验证工具链）：

```bat
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" x64
set "PATH=C:\Qt\5.14.2\msvc2017_64\bin;C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64;%PATH%"
set "INCLUDE=C:\Program Files (x86)\Windows Kits\10\Include\10.0.26100.0\ucrt;C:\Program Files (x86)\Windows Kits\10\Include\10.0.26100.0\shared;C:\Program Files (x86)\Windows Kits\10\Include\10.0.26100.0\um;%INCLUDE%"
set "LIB=C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0\ucrt\x64;C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0\um\x64;%LIB%"
cd /d D:\FastCAE\build_approadioss\FITK_Kernel\FITKCore
qmake D:\FastCAE\FastCAECodeBase\FITK_Apps\APPRadioss\FITK_Kernel\FITKCore\FITKCore.pro
nmake
```

## 6. 开工前自检清单

- [ ] `python --version` ≥ 3.9，`git --version` 正常
- [ ] 仓库自检两条命令通过（`solve.py` 退出码 0；测试 11 个 `OK`）
- [ ] `C:\Qt\5.14.2\msvc2017_64\bin\qmake.exe -v` 输出 Qt 5.14.2
- [ ] `cl` 可用、`rc.exe` 可调用
- [ ] `git submodule status` 无 `-` 前缀；一级 50 个目录、`APPRadioss` 嵌套 34 个目录非空
- [ ] 预编译 `AppRadioss.exe` 可启动，或 `qmake -r -tp vc` 能生成 `APPRadioss.sln`

## 7. 常见问题

| 现象 | 处理办法 |
|---|---|
| `git submodule update` 长时间卡住或极慢 | LFS 大文件在下载；中断后执行 `set GIT_LFS_SKIP_SMUDGE=1` 再重跑 |
| 子模块目录有 `.git` 但里面是空的 | 执行 `git -C <该子目录> reset --hard HEAD` |
| `--recursive` 报错退出（128） | 个别嵌套子模块固定的提交在远端已不存在；改用非递归 `--depth 1` 逐层拉取 |
| 路径过长报错 | `git config --global core.longpaths true` |
| `qmake` 不是内部或外部命令 | 未安装 Qt 或没把 `C:\Qt\5.14.2\msvc2017_64\bin` 加入 PATH |
| `rc.exe` 找不到 | 把 `C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64` 加进 PATH |
| `Create_Radioss_Sln.bat` 双击报错 | 脚本写死 VS2017 与旧 SDK 路径；按第 3 节改成自己的 `vcvarsall.bat` |
| `LNK` 链接错误 / 运行缺 DLL | 确认用的是 msvc2017_64 套件、x64 配置，并把 Qt `bin` 加入 PATH |

## 8. 相关文档

- `docs/data_contract.md`：接口契约 v1.0（`req.json` / `res.json` 字段、单位、符号、错误码）
- `docs/d1_morning_checklist.md`：D1 上午操作清单与开工验收标准
- `docs/collaboration_guide.md`：小组协作流程指南（分工、分支规范、评审与测试要求）
