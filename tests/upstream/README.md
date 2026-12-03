# v1.19.0 对照环境

基准提交为 `da6f80b281e3cf510fa58946c0beed3026aa0ef6`。归档 `reference-projects-v1.19.0.zip` 包含由发布版 `midscene-test create` 生成的六个工程、逐个运行 `midscene-test nodes` 的输出、共用的 npm 安装清单和锁文件，以及上游许可证。归档不包含 node_modules。各工程的 Node Spec 包含注册节点、字符串简写与完整输入 schema。

在 Python 仓库根目录可复跑以下 PowerShell 命令。Node 宿主使用 v24，Python 测试使用项目虚拟环境。联机模型和真机不参与这些用例。

```powershell
$ref = Join-Path $env:TEMP 'pymidscene-v119-offline'
Expand-Archive tests/upstream/reference-projects-v1.19.0.zip -DestinationPath $ref -Force
npm ci --prefix $ref --ignore-scripts --legacy-peer-deps --no-audit
$env:NODE_PATH = Join-Path $ref 'node_modules'
$env:MIDSCENE_UPSTREAM_ROOT = (Resolve-Path ../midscene-upstream).Path
node tests/upstream/model-routing.cjs
node tests/upstream/qwen-locate.cjs
node tests/upstream/connect-schemas.cjs
.\venv\Scripts\python.exe -m pip install -e ".[connect-server]"
.\venv\Scripts\python.exe -m pytest tests/upstream tests/core/test_qwen_locate_parity.py tests/core/test_config_callpath_fidelity.py
```

如需用系统已安装的 Chromium 跑浏览器事件测试，可将 `MIDSCENE_TEST_CHROMIUM` 设为该浏览器的可执行文件。官方 Connect 模拟设备取自上述上游检出。两个方向的互操作各启动本机临时端口，测试结束后关闭。

| 官方工程 | 实际注册节点数 |
| --- | ---: |
| Web | 37 |
| Android | 36 |
| iOS | 35 |
| Harmony | 36 |
| Computer | 30 |
| Connect | 29 |

`native-test/flow.yaml` 同时供官方 runner、Python 节点和 Python 调度的 JS 节点执行。将 `native-test` 复制到上述 npm 环境内，可从该目录运行 `midscene-test --config midscene.config.mjs`。Python 对等入口如下。

```powershell
pymidscene test tests/upstream/native-test/flow.yaml --config tests/upstream/native-test/project.py --result-dir midscene_run/native-test
```

用例应依次得到 3 和 6，文档清理阶段得到 7。`results.json` 和 `report.html` 记录每次尝试、各阶段的步骤和返回值。离线打开 HTML 后可从文件展开用例，点击步骤查看输入和输出。

续移植的模型协议、平台、Bridge 和 Playground 冒烟在 `test_remaining_migration.py`。通过 `NODE_PATH` 复用固定版本的 Playground 前端。若要运行真实扩展测试，从 [v1.19.0 发布页](https://github.com/web-infra-dev/midscene/releases/tag/v1.19.0) 获取 `midscene-extension-v1.19.0.zip`，解压后把 `MIDSCENE_TEST_EXTENSION` 指向含 `manifest.json` 的目录。测试在临时 Chromium 配置中连接 Python 服务，并使用两个本地测试页。

```powershell
.\venv\Scripts\python.exe -m pip install -e ".[computer,connect-server,playground,bridge]"
.\venv\Scripts\python.exe -m pytest tests/upstream/test_remaining_migration.py -q
```

Windows 原生桌面测试会聚焦自己的临时窗口。可在有交互桌面的会话里单独运行。

```powershell
$env:MIDSCENE_WINDOWS_DESKTOP_SMOKE = '1'
.\venv\Scripts\python.exe -m pytest tests/upstream/test_remaining_migration.py -k windows_desktop -q
```
