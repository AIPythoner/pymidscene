# PyMidscene 完整迁移 Midscene.js v1.19.0 计划

各批次已实现的公开入口、对照结果及待验收项记录在[移植进度](PORTING_PROGRESS.md)。六个平台的固定版本样例和复跑命令见[官方基准环境](../tests/upstream/README.md)。

**目标是让 Python 用户能够完成官方 v1.19.0 提供的全部用户工作流。** 范围包括 SDK、模型、脚本、CLI、全部设备平台、Test、Connect、Benchmark、录制、Playground、Studio、浏览器扩展和报告工具。验收以固定标签的最终行为为准，同时覆盖早于 v1.2.2 已存在、Python 尚未实现的能力。

**完成口径。** SDK、规划与执行、模型协议、设备控制、测试运行器、服务端和 CLI 应由 Python 提供。浏览器扩展、HTML 报告、桌面壳与浏览器内脚本可复用官方前端资产；Python 发行物必须提供安装或连接入口，并让用户从该入口完成同一工作流。对 Puppeteer、Vitest、Rstest 和既有 JS 自定义节点等依赖 JS 宿主的接口，交付 Python 对等入口及可执行的宿主互操作适配。调用官方 Node SDK 代理整个任务仅用于过渡。仅列出链接或标为“仅适用于 JS”不能关闭这些工作项。

**使用方式。** [逐项验收清单](UPSTREAM_SYNC_v1.19.0_INVENTORY.md)列出 23 个包、9 个应用、包导出子路径及静态符号、16 个 bin 名、Agent 的 72 个公开成员、116 个中央配置键、25 个模型家族，以及两代 YAML 的入口。从阶段 0 建立官方对照样本；第一项 Python 功能改动是定位模型路由。以下路径和新增模块均为实施建议，版本、入口名称和上游来源已按固定快照核对。

## 版本与比较范围

| 对象 | 2026-12-02 核实结果 | 用途 |
| --- | --- | --- |
| 官方目标 | `v1.19.0`，`da6f80b281e3cf510fa58946c0beed3026aa0ef6`。核对时 GitHub 最新 Release、远端 main 和 npm 的 `@midscene/core@latest` 对应同一版本 | 新检出在 Python 仓库同级的 `../midscene-upstream/`，本轮按标签验收 |
| 官方比较起点 | `v1.2.2`，`adb07a9cca1a14ef8d003e0dc1504ecaf1665f13` | 旧参考目录 `../midscene-main/` 的根清单与该标签一致，`agent.ts` 在 Sleep/Finalize、动作后等待上已有差异。此标签用于比较官方版本，Python 上一次精确同步到哪个提交仍未知 |
| Python 起点 | `0.7.0`，`332e0fc76b93c135654d74f5998f5d4b4e41ff3b` | 按当前实现和测试判定缺口。历史进度表中的 `aiWaitFor` 已有 `ai_wait_for`，多步操作已有 `ai_act` |

两个官方标签间共有 1,179 个提交。端点快照有 3,940 个文件变化，其中 core、shared、web-integration、android、ios、webdriver、cli 七个包的 `src/` 就有 548 个文件变化。模型适配器拆目录、测试数据和产品前端都计入上游规模，实际移植工作按下面的可观察行为拆分。[官方版本比较](https://github.com/web-infra-dev/midscene/compare/v1.2.2...v1.19.0) · [v1.19.0 发布说明](https://github.com/web-infra-dev/midscene/releases/tag/v1.19.0)

在 Python 仓库根目录可复查两个快照。官方检出为浅克隆，本地已具备下列命令所需的两个标签。

```powershell
git -C ../midscene-upstream rev-parse v1.2.2 v1.19.0 HEAD
git -C ../midscene-upstream diff --shortstat v1.2.2 v1.19.0
git -C ../midscene-upstream diff --find-renames --name-status v1.2.2 v1.19.0 -- packages/core/src packages/shared/src packages/web-integration/src packages/android/src packages/ios/src packages/webdriver/src packages/cli/src
```

## 实施顺序与验收

### 阶段 0 · 建立可运行的官方基准

1. 以固定 Git 提交、npm 发布物、仓库锁文件运行官方样例。在安装后的 JS 包上复核附录中的显式导出、通配符、CLI、类成员及类型声明；将重载、继承、默认值、弃用别名、回调和动态设置拆成测试参数。用 v1.2.2 的对应入口识别删除与替代行为。改动较多的内部文件按所服务的外部行为归入用例。
2. 为 Web、Android、iOS、Harmony、桌面和 Connect 各准备可复用的最小项目。从官方 runner 导出实际生效的 Node Spec。给内置节点、自定义节点、命名空间、平台动作和旧 YAML 别名登记输入 schema、输出、报错和退出码。特别核对文档与运行时清单有差异的节点，以固定版本执行结果为依据。
3. 录制离线比较样本：模型请求和回包、原始截图与坐标、动作事件、缓存文件、报告 dump、CLI 输出和退出码。样本保存上游提交、平台、输入和复现命令；比较时只归一化时间、随机 ID、临时目录等非契约字段。另准备真机、桌面、浏览器宿主及模型账户的验收环境。
4. 将附录中的每个目标入口分派到下面各批。从 Python 公开入口复跑，登记已有实现、具体差异和复用位置。第一批可先使用四个不同的模拟模型端点，其他批次的盘点可以并行。未能运行的入口保留待验证及环境依赖。

### 阶段 1–7 · SDK、平台、运行器和基准

下表中的 JS 路径从官方仓库根目录起算，Python 模块路径从 `pymidscene/` 包目录起算。每批先取固定标签的 JS 用例或输出，记录输入、动作序列、结果或错误，再让 Python 的公开入口跑同一场景。

| 批次 | 上游行为与 Python 落点 | 合并该批的验收条件 |
| --- | --- | --- |
| 1 · 独立定位模型 | 对照 `packages/shared/src/env/{types,parse-model-config,model-config-manager}.ts` 和 `packages/core/src/agent/agent.ts`。在 `shared/env/` 增加 locate 配置，在 `core/agent/agent.py` 接通普通定位、deepThink 两段和通过点击触发的定位。先覆盖现有模型家族。 | 给 default、insight、planning、locate 配置不同的模拟端点，记录每次实际请求的模型、超时与用途。定位用 locate，查询用 insight，规划用 planning。未配置 locate 模型时，定位回退 default。旧项目若专门把视觉模型配在 Insight，升级说明给出迁至 `MIDSCENE_LOCATE_MODEL_*` 的示例。 |
| 2 · 模型适配与定位结果 | 对照 `packages/core/src/ai-model/{model-adapter,models,workflows}/`。在 `core/ai_model/`、`shared/utils.py` 及 Agent 的实际请求入口对齐协议、提示词顺序、重试和坐标解析。先回归 Doubao、Qwen、Gemini、Auto-GLM，再按上游 registry 分批增加 Jev 等模型与 endpoint、协议、流式响应配置。 | 用固定截图、模型回包和错误回包比较两端的请求结构、最终像素点、找不到目标的结果与重试次数。覆盖不同分辨率、裁剪偏移和拒识；每个新增家族至少通过一次请求构造和结果解析。真实服务的准确率另行记录。 |
| 3 · Agent 上下文与缓存 | `packages/core/src/agent/{prompt-context,task-cache,tasks,agent}.ts` 对应 `core/agent/{agent,task_cache}.py`。接入 `setAIContext` 的目标范围、覆盖与清除，贯通提示词、报告和缓存键。补齐错误命中后标记失效、重规划成功后原位替换，保留同提示词多条有效记录。 | 对照上游 `prompt-context.test.ts`、`task-cache-poisoning.test.ts` 和 `task-cache-empty-flow.test.ts`。两端互读 YAML，验证有/无上下文、重复提示词、空计划、只读缓存及 `flush_cache(clean_unused=True)`。旧版 Python 写出的缓存纳入样本。 |
| 4 · 三个平台的动作 | Web 对照 `packages/web-integration/src/web-page.ts`，落在 `web_integration/playwright/` 和 Agent 的输入分派。Android 对照 `packages/android/src/{device,ui-tree-capture,scrcpy-device-adapter}.ts`，从现有 `android/device.py` 的 ADB、IME、多屏设置接入。iOS 按 v1.19.0 的 WDA 显示器选择、尺寸和错误语义修改 `ios/{device,webdriver_client}.py` 及 CLI 参数映射。 | Playwright 本地页面记录光标中间输入、选区替换、一次性输入时的事件与最终值。Android 用旋转且非默认屏的截图和动作命令核对屏号及坐标。iOS 模拟 WDA 未采纳显示器或返回错误几何信息，必须显式失败；再用分屏设备验证截图和点击落在同一目标上。[iOS 修复及对应测试](https://github.com/web-infra-dev/midscene/pull/3442) |
| 5 · YAML、测试运行器与报告 | 在 `cli/{yaml_script,player,batch_runner}.py` 上先验证现有 `tasks/flow`。随后对照 `packages/test/src/{parser,engine,runtime,report}/` 分批接入新 runner 的节点、文件并发、重试和产物目录。参考 `apps/report/`、`packages/core/src/dump/` 更新 `core/{dump,js_react_report_generator}.py` 和 `resources/report_template/`。 | 共用上游 `packages/test/tests/fixtures/legacy-compatibility/` 的跨目录配置、并发重试隔离和标量输出样例，核对退出码、步骤与产物。旧报告样本和新 dump 均能打开。用新 wheel 在干净环境生成报告，浏览器离线验证总览到用例的跳转、上下文、截图和静态资源。[报告改版](https://github.com/web-infra-dev/midscene/pull/3449) |
| 6 · Connect 设备接入 | v1.19.0 新增 `packages/connect/src/{client,device,primitives,schema,server}.ts`。先写 Python HTTP 客户端适配现有 `web_integration/base.py` 设备接口，随后将 `connect` 接入 `cli/agent_factory.py`。第二步再实现供官方客户端调用的 Python 设备服务端。 | 用上游 `packages/connect/tests/fixtures/mock-device.mjs` 启动本机服务。验证 `/api/info` 协议版本、Bearer 认证、截图尺寸、原语与自定义动作、错误码和关闭。服务端完成后反向用官方 JS 客户端跑同一流程，分别记录双向互通状态。[Connect 发布 PR](https://github.com/web-infra-dev/midscene/pull/3430) |
| 7 · Grounding Benchmark | 用 `packages/benchmark-grounding/testcases/` 和 `packages/cli/src/benchmark-grounding/` 作为批次 2 的数据与评分基准。正式 CLI 入口可在批次 5 后增加。数据集有 Web 100 题、Mobile 100 题，按案例 ID 读取官方检出，保留来源和许可信息。 | 先用固定预测验证类别、拒识和命中判定与官方评分相同。随后才用同一模型版本、输入尺寸和参数运行两端，分别输出逐题差异、准确率、耗时、用量与可获得的成本；报告中写明有效样本和请求失败数。[官方基准与工具](https://github.com/web-infra-dev/midscene/pull/3403) |

批次 1 和 2 决定定位基线，批次 3 决定缓存与报告里的上下文含义。平台动作可按 Web、Android、iOS 独立合并。Connect 客户端可在设备接口明确后并行，Benchmark 的离线评分可提前到批次 2。新版 Test 总览需要运行器先产生套件级结果，仅替换 HTML 无法验收该功能。

### 阶段 8–10 · 新平台、产品入口与最终交付

| 批次及依赖 | 必交付内容 | 通过条件 |
| --- | --- | --- |
| 8 · 所有新增设备平台。依赖批次 3 的设备动作契约，可与 5–7 并行 | Python 的 Windows、macOS、Linux 与 Harmony 原生适配、Agent 工厂、平台 CLI、YAML 和 Test 入口。桌面共用部分包含远程 RDP，Linux 包含 Xvfb，Harmony 使用 HDC。分别列出发现设备、连接、截图、输入、动作发现、启动/终止和资源释放的适用项。 | 各目标操作系统执行相同的“截图 → 定位 → 操作 → 断言”流程；另测显示缩放、多屏、断连、访问权限与清理。RDP 和 Xvfb 单独跑，Harmony 在可操作设备上复跑。每条记录含平台版本、驱动、事件或截图。 |
| 9 · 完整工具链。依赖 4–6 的控制/数据协议；各平台 Playground 随 8 收口 | 交付 Python Playground 服务及各平台启动器、Recorder 录制与重放、Chrome Bridge 后端和扩展连接、Studio 的 Python 执行与项目会话、Visualizer、报告查看/徽章、Skills 动作 CLI。为 JS 宿主 fixture、reporter、插件和配置模块提供薄适配，并提供 pytest 对应入口。每项在附录中有独立来源。 | 从 Studio 或 Playground 建会话，录制表单、编辑步骤、导出、用 Python 重放、打开报告；从官方扩展切换标签并验证事件；各平台预览可操作；徽章的统计与错误响应正确。相同工作流分别从 pytest 及官方所支持的 JS 宿主启动，核对步骤、错误、产物和关闭后的资源。 |
| 10 · 发行与迁移。依赖 1–9 | 形成可安装 wheel/sdist、平台依赖或 extras、静态资源与驱动来源清单、Python API/CLI 参考、平台安装文档、示例、0.7.0 升级指南和退役项清单。JS 示例、构建脚本和 CI 中影响用户的功能逐项落到 Python 示例、构建或安装测试。 | 在受支持的 Python 及操作系统矩阵从干净环境安装，按发布文档启动各入口；验证资源完整、离线报告、可选平台依赖及错误提示。运行仓库全套、跨语言、真机和宿主互操作测试，生成逐项结果与发布兼容表。 |

### 分批交付和关闭规则

| 交付里程碑 | 依赖 | 可交付结果 |
| --- | --- | --- |
| 可对照的 Python SDK | 0–3 | 确定模型用途与适配器、公开 Agent API、动作生命周期、缓存和观察结果。对已支持能力可先发增量版。 |
| 可复现的自动化工程 | 4–7 | 现有三个设备平台、两代脚本、报告、Connect 和基准可从安装后的 Python 入口完成。 |
| 全平台工作流 | 8–9 | 在原生平台、官方 UI、宿主插件和 Python 入口复跑同一项目；验证断连、重试、取消、数据保存及清理。 |
| v1.19.0 完整迁移 | 10 | 附录所有目标项均已关闭，逐项证据可复现，平台与产品工作流全部通过。 |

每条证据记录使用「上游包/入口和标签、Python 模块/命令、实现提交、对照输入、预期与实际、自动测试或实机记录、验证环境、状态」。例如 `aiLocate` 至少分出默认模型回退、专用模型、点/框/拒识、缓存命中和取消。若云模型行为随时间变化，先用相同录制响应精确比较，再在同模型版本与参数下比较在线结果；记录失败样本及统计波动。任一必交付平台缺设备、鉴权缺账号、宿主缺装包或跨端结果仍有差异时，对应条目保持未关闭。

以下兼容用例应随对应批次落实。

- **模型用途与能力回退。** 上游 `models/model-fallback.ts` 会在指定模型不支持当前任务时尝试 default，default 仍不支持则报错。报告应保留原始请求用途。用同一条输入覆盖正常、回退和报错三条路径。
- **深度定位与规划。** 单步定位的首选参数是 `deepLocate`，旧 `deepThink` 仍是定位别名；在 `aiAct` 中 `deepThink` 控制规划，`deepLocate` 单独控制定位，显式 `effort` 优先。Python 保留已有 `deep_think` 调用，同时增加 `deep_locate`；从 SDK、YAML 和 CLI 分别验证两个参数同时出现时模型选择、请求次数与坐标。
- **定位返回值。** JS 的公开 `aiLocate` 保留模型返回的矩形；只有中心点时生成近似的 8×8 矩形。Python 的 `ai_locate` 当前允许返回 `None`。为点、框、拒识分别固定两端样例，在 Python API 文档标明返回形式，保留已有调用者判断失败的方式。
- **缓存失效时机。** Python 已会在命中记录的 XPath 无法解析时重定位。需要额外覆盖的是 XPath 能解析、实际动作却失败的情况。用同一描述连续命中两个不同元素，验证只替换导致重规划的那一条。

## 第一批可直接执行的任务

1. 在 `tests/core/test_config_callpath_fidelity.py` 中为四类模型用途设置可区分的模型名，分别覆盖环境变量、显式 `model_config` 和缺省回退。保留只配置 default、只为查询指定 insight 的升级用例。
2. 沿 `ai_locate → _locate_section / _locate_element_in_image` 核对所有模型选择与实际发请求的位置；同时检查 Auto-GLM 分支和 `ai_click` 的缓存未命中路径。用 `ai_query` 和一次规划调用作为对照，确保没有误改用途。
3. 在 `tests/core/test_deepthink_locate.py` 录下两次定位请求，断言模型选择与最终坐标。在模型文档中给出旧配置到四种用途的映射。该批应可独立合并并验证，无需等待新模型或设备。

## 上游差异覆盖表

按 `git diff --find-renames --name-status v1.2.2 v1.19.0` 的每条记录计一次。重命名归入目标目录，删除归入原目录。共 3,068 项新增、500 项修改、296 项删除、76 项重命名。下表列出全部来源以及建议处理方式。数字包含代码、测试、素材和文档。

| 来源（省略包名前的 `packages/`） | 条数 | 迁移去向 |
| --- | ---: | --- |
| core、shared | 695 | 批次 1–3、5，加上下表中的 Agent 生命周期、观测、报告导出和 Skills CLI |
| web-integration、android、ios、webdriver | 407 | 批次 4；浏览器连接、文件选择及 WebDriver 会话另设验收 |
| cli、test | 326 | 批次 5；分别验收旧 YAML 和原生 Test 项目 |
| connect、benchmark-grounding | 633 | 批次 6–7；区分协议、运行器和数据集 |
| computer、computer-linux、computer-mac、computer-win、harmony | 156 | 批次 8 按平台交付原生适配与验收记录 |
| apps/report、visualizer | 342 | 批次 5；复用官方渲染器，验收 Python 产物 |
| recorder、apps/recorder-form、apps/chrome-extension、apps/studio | 337 | 录制、回放与 Chrome Bridge 互通，界面沿用官方实现 |
| playground、playground-app、四个平台的 playground 包（android、ios、computer、harmony），以及 apps 下的 playground、android-playground、computer-playground | 181 | 核对会话、截图预览与动作协议，用官方界面验证兼容能力 |
| android-mcp、ios-mcp、mcp、web-bridge-mcp、evaluation | 163 | 检查删除及跨目录迁移。上游 MCP 最后支持版本为 1.9.8，当前入口为 Skills 和平台 CLI；旧 evaluation 的样例按用途核对，避免把旧测试集当作新定位基准 |
| apps/site、examples、apps/badge | 526 | 提取对外规范、弃用说明和可执行样例；报告徽章对照上游产物 |
| 根文件、.github、.husky、.vscode、scripts | 174 | 筛出影响安装、运行时依赖、打包资源和 CI 测试结果的变化，落实到 Python 项目对应位置 |
| **合计** | **3,940** | **所有变更目录已归类** |

## 补充工作项与验收样例

| 并入阶段 | 原计划需要补细的部分 | 验收样例 |
| --- | --- | --- |
| 1–2 · 模型与鉴权 | 按 `packages/core/src/ai-model/models/registry.ts` 逐家族列出任务能力，核对 Jev、Kimi、DeepSeek、MiMo 等的实际请求协议和回退。单列 `core/src/siwc.ts`、`cli/src/siwc-command.ts` 的订阅登录与凭据刷新。 | 固定请求与响应覆盖每个声明支持的家族；对 SIWC 用模拟授权响应覆盖过期、刷新失败、重新授权及 API Key 模式共存。真实账号验收单独记录。 |
| 2–3 · Agent 运行过程 | Python `ai_act` 当前公开参数为 `task_prompt`、`use_cache`。补查上游 `effort`、取消、动作就绪回调、进度监听与移除、`metrics` 按模型和用途汇总、`startObserving` 采帧及冻结上下文。 | 运行中取消后核对剩余动作与终态；重复订阅再移除后核对事件次数；冻结/解冻比较截图；观察窗口无帧、超时和主动结束均释放资源；用固定 usage 核对汇总。上游参照 `agent-progress-bus.test.ts`、`agent-metrics.test.ts`、`agent-ui-observer.test.ts`、`freeze-context.test.ts`。 |
| 3–4 · 动作与设备公开入口 | 核对动态动作声明/调用、`aiMiddleClick`、`aiPinch`、`aiLongPress`、`aiClearInput`。Web 增列 CDP、Chrome Bridge、多标签/弹窗、上传和 Playwright fixture；WebDriver 复查已有 `pymidscene/webdriver/client.py` 的会话管理。 | 本地双标签页切换后截图和动作命中同一页；真实文件选择器验证选中路径与取消分支；同一动作从 SDK 和 YAML 分别触发；WDA 会话失效、重建与释放各跑一次。Puppeteer、Vitest、Rstest 的专属入口记录其 Python 对应方式。 |
| 5 · 原生 Test 项目与报告消费 | 除旧 `tasks/flow` 外，补核节点命名空间、自定义节点的输入输出、变量、项目配置、资源生命周期及 Markdown/Gherkin 入口。报告补充合并、拆分、外部截图、Markdown 输出、监听与最终写盘。 | 同一官方样例在两端核对变量与重试结果；自定义节点参数错误能定位到节点；多个并发 case 的截图隔离；将 Python 产物交给官方报告工具，核对合并后的用例数、失败状态和截图引用。 |
| 5 · 平台 CLI 与退役项 | 参照 `packages/core/src/skill/` 和 `packages/shared/src/agent-tools/`，核对动作发现、平台参数、会话复用、命令输出与错误格式。在迁移说明中记录已退役的 MCP 包与配置替代项。 | 由 CLI 枚举设备动作，调用一项动作，再检查报告路径和失败退出码；旧 MCP 用户可按文档找到对应的平台命令。 |
| 8 · 新平台 | 将 Windows、macOS、Linux、Harmony 拆成独立能力项。桌面涉及 DPI、键鼠及截图，Linux 另有 Xvfb 路径，Harmony 使用 HDC。Connect 能力只计入远端设备协议。 | 在四个平台分别执行截图、定位、点击、输入、断开重连；Windows 加多 DPI，Linux 加虚拟显示，Harmony 加 HDC 断连。缺少运行环境的项目标记待实机验收。 |
| 5、6 之后 · 官方前端互操作 | 为 Studio、Recorder、Playground、Chrome 扩展分别指定入口和数据格式；优先复用官方 UI。扩展 Bridge 与 Connect 分别验证。 | 录制一个本地表单并由 Python 重放，检查结果与失败步骤；官方查看器打开 Python 报告；Playground 连接已声明支持的设备并核对预览、动作结果。 |

## 如何判定完整同步

1. **能力清单覆盖两个端点。** 逐包对照两个标签的 `package.json` 中的 `exports`、`bin`，以及各导出入口的公开符号、参数、默认值、环境变量、YAML 节点和报告格式。目标标签中的公开入口一律纳入，含自 v1.2.2 起无文件变化的旧能力。源标签已移除的入口记录替代方式。
2. **每项有可复核的结论。** 对每个入口登记「上游符号与标签 → Python 公开入口或宿主适配 → 差异 → 测试名/样例 → 验证环境 → 状态」。状态区分为待实现、部分支持、待验证、原生已通过、互操作已通过、上游已退役。模拟响应与真机验证分开记录。
3. **关闭条件适用于全部目标能力。** 阶段 0 按发布物扩展后的目标清单中，待实现、部分支持、待验证、未分配及无证据的有效入口须全部归零。Python 原生入口以同输入的对照用例关闭；依赖浏览器或 JS 宿主的部分以 Python 驱动的实际互操作记录关闭。类型和元数据随使用方样例与打包测试关闭。历史退役项须给出目标标签依据和已有用户迁移路径。已知缺口可以随阶段版公布，最终版本须逐项消除。

## 验证基线与后续同步

本次在 Windows、Python 3.12.10、Python 提交 `332e0fc` 上运行下列 383 个选定用例，全部通过。覆盖核心、CLI、设备适配、缓存及源码环境的报告冒烟。真机分屏、在线模型、两种语言的缓存互读和已安装 wheel 的报告测试属于后续迁移验收。

```powershell
.\venv\Scripts\python.exe -m pytest tests/core tests/cli tests/android tests/ios tests/test_cache.py tests/packaging/report_smoke.py -q
```

每批把上游标签、JS 参考用例、Python 用例、验证环境和仍有差异的行为写入移植进度；变更默认行为时同步更新升级说明。发布前重跑选定回归集、仓库全套测试和本批互操作样例，分别记录跳过项与真机结果。下一轮从最后一个**验收通过的模块标签**比较到新 release，尚未迁完的模块继续沿用本表起点。
