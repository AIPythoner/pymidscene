# pymidscene CLI

用自然语言 YAML 脚本驱动 web / Android / iOS 自动化。对齐 Midscene.js 的
`@midscene/cli`(YAML 脚本与 flow 执行契约)。

## 安装与入口

CLI 随包安装,提供 `pymidscene` 命令(等价 `python -m pymidscene.cli`):

```bash
pymidscene ./script.yaml                 # 跑单个脚本
pymidscene ./scripts/                     # 跑目录下所有 *.yaml
pymidscene --files a.yaml b.yaml          # 显式多文件
pymidscene --config ./suite.yaml          # 索引 yaml 的 files: 列表
```

模型通过环境变量配置(`MIDSCENE_MODEL_NAME` / `MIDSCENE_MODEL_API_KEY` /
`MIDSCENE_MODEL_BASE_URL` / `MIDSCENE_MODEL_FAMILY`)。当前工作目录下若有 `.env`,
启动时会自动加载。

## 命令行选项

| 选项 | 说明 | 默认 |
| --- | --- | --- |
| `<path>` | 文件 / 目录 / glob | — |
| `--files a.yaml b.yaml` | 显式文件/ glob 列表 | — |
| `--config suite.yaml` | 索引 yaml(含 `files:` 数组) | — |
| `--concurrent N` | 并发文件数 | 1 |
| `--continue-on-error` | 出错继续跑其余文件 | false |
| `--headed` | 浏览器有头模式 | false |
| `--keep-window` | 跑完不关浏览器(强制有头) | false |
| `--share-browser-context` | 多个 web 文件共用一个浏览器会话/cookie | false |
| `--summary name.json` | 汇总索引文件名 | `summary-<ts>.json` |
| `--dotenv-override` / `--dotenv-debug` | 控制 `.env` 加载 | false |
| `--web.* / --android.* / --ios.*` | 目标环境覆盖,如 `--web.viewportWidth 1920` | — |

退出码:全部成功为 `0`,任一失败 / 部分失败 / 未执行为 `1`。

## YAML 脚本结构

顶层恰好一个平台块(`web` / `android` / `ios` / `computer` / `harmony` / `connect` / `interface`,`target` 是 `web`
的废弃别名),加可选 `config` / `agent`,再加 `tasks`:

```yaml
web:
  url: https://example.com
  viewportWidth: 1280
  output: ./result.json        # 不写则落到 midscene_run/output/

tasks:
  - name: do something
    continueOnError: false
    flow:
      - aiTap: the login button
      - aiInput: the username field
        value: alice
      - aiKeyboardPress: Enter
      - aiWaitFor: the dashboard is visible
        timeout: 15000          # 毫秒
      - aiQuery: "{ count: number }"
        name: stats             # 结果按 name 存入 output JSON
      - aiAssert: the page shows the dashboard
```

支持 `${VAR}` 环境变量插值(注释行除外)。

### flow 步骤一览

- 交互:`aiTap` `aiHover` `aiRightClick` `aiDoubleClick` `aiClearInput`
  `aiInput`(`value` + 可选 `mode: replace|append|clear`)、`aiKeyboardPress`
  (`keyName` + 可选 `locate` 先聚焦)、`aiScroll`(`direction`/`distance`/`scrollType`)
- 自主任务:`ai` / `aiAction`(plan-execute-replan 循环)
- 提取/断言:`aiQuery` `aiNumber` `aiString` `aiBoolean` `aiAsk` `aiLocate`
  `aiAssert`、`aiWaitFor`(毫秒超时)
- 其它:`sleep`(毫秒)、`javascript`(web)、`aiDragAndDrop` `LongPress` `Swipe`
  (用 `ai_locate` 把定位描述桥接成坐标)、`launch` `runAdbShell`(Android)
  `runWdaRequest`(iOS)

有返回值的步骤(`aiQuery` 族、`aiAssert`、`javascript` 等)按 `name` 写入
`--output` JSON;没写 `name` 则用自增整数下标。

## 与 Midscene.js 的有意差异

- `--web.* / --android.*` 覆盖只在脚本声明了同类目标(或无目标)时叠加,不会
  给一个 Android 脚本平白塞 web 块。
- 批量里某个 yaml 解析失败时记为该文件 `failed` 并继续其余文件(退出码仍 1),
  而非整批中止。
- `--files` 匹配 0 个文件时退出码 1(fail-loud)。
- summary 的 `generatedAt` 用确定性的 ISO-8601。

## v1.19.0 迁移期间新增的入口

要从命令行连接设备，可运行 `pymidscene connect info --url http://127.0.0.1:5820` 枚举服务端声明的原语和自定义动作。`pymidscene connect action NAME PARAMS` 和 `pymidscene connect primitive NAME PARAMS` 接受 JSON 对象。`pymidscene connect serve device.py` 启动一个导出 `device = ConnectDevice(...)` 的 Python 设备。

- `pymidscene test FILE.yaml --config project.py --result-dir results` 执行原生 `cases/steps` 文档。一次可以传多个文件，`--concurrency` 控制同时运行的文件数。配置模块导出 `project = TestProject(...)`。可用 `Node` 注册异步 Python 函数，用 `agent_nodes()` 注册已有 Agent 操作，通过 `file_setup` 的异步上下文管理器提供该文件的 Agent。已有 JS 节点数组可用 `async with js_nodes(module) as nodes` 加载，节点在持久 Node 进程中执行。对照样例见 [native-test](../tests/upstream/native-test/project.py)。
- 旧版 `tasks/flow` 的设备目标支持 `connect: {url: "http://127.0.0.1:5820"}`。可用 `MIDSCENE_CONNECT_TOKEN` 传入 Bearer 令牌。SDK 用 `await RemoteDevice.connect(...)` 打开远端设备，用 `await device.destroy()` 关闭客户端。安装 `pymidscene[connect-server]` 后，`pymidscene.connect.server.serve_device` 可将 Python 设备提供给官方客户端，设备定义与双向用例见 [Connect 互操作测试](../tests/upstream/test_connect_interop.py)。
- `pymidscene benchmark-grounding score --dataset PATH/testcases --predictions predictions.json` 对录制预测离线评分。输入为按官方案例 ID 索引的 JSON 对象，值可为 `{"type":"POINT","center":[x,y]}`、`{"type":"REFUSAL"}` 或 `{"type":"ERROR","error":"timeout"}`。点坐标使用原图像素。标准输出包含数据来源、逐题结果、请求错误数和百分制准确率。

## v1.19.0 平台和工具入口

本地桌面需要 `pymidscene[computer]`。Linux X11 的输入依赖 `xdotool`，无现有 DISPLAY 的会话使用 Xvfb。macOS 需要允许屏幕录制与辅助功能。RDP 使用固定版本上游的原生助手，可通过 `MIDSCENE_RDP_HELPER` 指定已安装的二进制路径。Harmony 使用 PATH 或 `HDC_HOME` 中的 HDC，也接受 `--target` 中的 `hdcPath`。

```powershell
pymidscene computer devices
pymidscene computer screenshot --output desktop.png
pymidscene harmony devices
pymidscene harmony --device-id DEVICE_ID screenshot --output harmony.jpeg
pymidscene test create ./harmony-test --platform harmony
pymidscene test nodes --platform harmony
```

旧版任务文件使用顶层 `computer:` 或 `harmony:`。Computer 接受 `displayId`、`headless` 或 RDP 的 `host` 与连接选项。Harmony 接受 `deviceId`、`hdcPath`、`appNameMapping` 和 `launch`。使用 SDK 构造平台 Agent 时，在 `finally` 中调用 `await agent.destroy()` 关闭设备并保存报告。

Playground 通过 `pymidscene[playground]` 安装 Python 服务。服务使用 npm 安装的 `@midscene/playground@1.19.0` 的 `static` 目录。默认从当前目录的 `node_modules` 或 `NODE_PATH` 查找，也接受 `--frontend`。打开命令输出的本地 URL 后创建会话。

```powershell
npm install @midscene/playground@1.19.0
pymidscene web --url https://example.com playground
pymidscene computer playground
pymidscene recorder replay ./recording.json --platform web --target '{"url":"https://example.com"}'
```

录制服务接收预览中的动作，`GET /recorder/export` 导出可回放的 JSON。浏览器扩展使用 `pymidscene[bridge]`。在 YAML 的 `web` 块设置 `bridgeMode: currentTab` 或 `bridgeMode: newTabWithUrl` 后，从扩展连接 CLI 输出的地址。使用 Puppeteer 等 JS 宿主启动的 Chrome 时，可在同一个 `web` 块指定 `cdpEndpoint`。本地 HTML 可用 `serve` 指向页面目录，搭配 `pymidscene[playground]` 启动回环 HTTP 服务。

```powershell
pymidscene model check
pymidscene model verify
pymidscene model benchmark-grounding prepare --testcases ../midscene-upstream/packages/benchmark-grounding/testcases
pymidscene model benchmark-grounding run --testcases ../midscene-upstream/packages/benchmark-grounding/testcases --names WEB-v1-001 --output benchmark.json
pymidscene model benchmark-grounding report benchmark.json --output benchmark.html
pymidscene report merge run-a/results.json run-b/results.json --output merged
pymidscene report badge merged/results.json --style card --output badge.svg
pymidscene report view merged
```

`model verify` 和基准的 `run` 会请求已配置的模型。Test YAML 可通过 `pytest -p pymidscene.test.pytest_plugin --midscene-config midscene.config.py cases/` 执行。JS 宿主可加载 Python 包内的 `test/host-runner.cjs` 启动同一个运行器。
