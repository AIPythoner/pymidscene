# v1.19.0 完整迁移验收清单

各批次的运行结果和仍有差异的入口见[移植进度](PORTING_PROGRESS.md)。下表继续保留整包验收条件；局部用例通过的包仍按部分支持处理。

与[完整迁移计划](UPSTREAM_SYNC_v1.19.0.md)配套使用。上游提交为 `da6f80b281e3cf510fa58946c0beed3026aa0ef6`，Python 起点为 `332e0fc76b93c135654d74f5998f5d4b4e41ff3b`。本表登记待验收范围；“已有定义”只说明在 Python 源码中找到了入口。

## 包、应用和负责人可领取的交付项

表中 Python 路径均相对于 `pymidscene/` 包，`docs/`、`examples/` 除外。新模块的名字是规划建议。所有行初始状态均为待对照验收。每批在对应行或其测试记录中补上用例、环境、Python 提交、实际结果和未通过项。

| 上游目录 | 批次 | Python 交付目标 | 行为验收 |
| --- | --- | --- | --- |
| `apps/android-playground` | 9 | Playground 前端资源 + Python 服务 | 在官方对应界面完成会话连接、截图与真实动作闭环 |
| `apps/badge` | 9、10 | 建议报告徽章端点 | 合法参数返回 SVG；无效值、跳过数和缓存响应按官方样例验证 |
| `apps/chrome-extension` | 9 | 浏览器扩展资源 + Python Bridge | 安装后选择标签页、建立连接、跑任务并断线恢复 |
| `apps/computer-playground` | 9 | Playground 前端资源 + Python 服务 | 在官方对应界面完成会话连接、截图与真实动作闭环 |
| `apps/playground` | 9 | Playground 前端资源 + Python 服务 | 在官方对应界面完成会话连接、截图与真实动作闭环 |
| `apps/recorder-form` | 9 | 录制表单资源 + Python 录制服务 | 表单修改步骤、保存并从 Python 重放 |
| `apps/report` | 5、9 | resources/report_template/ | 在已安装的 wheel 中打开离线单案与套件报告，核对统计和导航 |
| `apps/site` | 10 | docs/、examples/ 与 API 参考 | 从干净环境执行每条适用的 Python 快速入门和升级示例 |
| `apps/studio` | 9 | 桌面壳 + Python 会话及项目服务 | 从桌面启动、建项目、预览、录制、执行、打开报告及退出 |
| `packages/android-playground` | 9 | 建议 playground/ 的 android 启动器 | 从安装后的 CLI 启动、连接相应设备、预览并执行动作 |
| `packages/android` | 4、5 | android/ | 同设备比较截图、触控、IME、包管理、UI 树和断连 |
| `packages/benchmark-grounding` | 7 | 建议 benchmark_grounding/ | 固定 200 道题和预测结果比对评分，再做在线对照 |
| `packages/cli` | 5、7、9 | cli/ | 参数、标准输出、标准错误、退出码、路径和取消逐命令对照 |
| `packages/computer-linux` | 8 | 建议 computer/linux.py | 真实图形会话及 Xvfb 输入、截图和退出释放 |
| `packages/computer-mac` | 8 | 建议 computer/macos.py | Retina 显示缩放、键盘及系统权限失败/恢复 |
| `packages/computer-playground` | 9 | 建议 playground/ 的 computer 启动器 | 从安装后的 CLI 启动、连接相应设备、预览并执行动作 |
| `packages/computer-win` | 8 | 建议 computer/windows.py | 多 DPI、多显示器截图点位与真实键鼠事件 |
| `packages/computer` | 8 | 建议 computer/ | 本机、远程 RDP 与虚拟显示各验证同一动作轨迹 |
| `packages/connect` | 6 | 建议 connect/ | 官方与 Python 客户端/服务端交叉组合，核对握手、预览、动态动作和断连 |
| `packages/core` | 1–5 | core/、core/agent/、core/ai_model/ | 同输入比较动作、返回、错误、缓存、用量和报告；含 internal 入口的上层运行器 |
| `packages/harmony-playground` | 9 | 建议 playground/ 的 harmony 启动器 | 从安装后的 CLI 启动、连接相应设备、预览并执行动作 |
| `packages/harmony` | 8 | 建议 harmony/ | HDC 枚举、启动、截图、手势、输入和断线重连 |
| `packages/ios-playground` | 9 | 建议 playground/ 的 ios 启动器 | 从安装后的 CLI 启动、连接相应设备、预览并执行动作 |
| `packages/ios` | 4、5 | ios/ | 模拟器和真机比较截图、输入、WDA 分屏与重连 |
| `packages/playground-app` | 9 | Playground Web 静态资源 + Python 服务 | 浏览器打开界面、操作设备、检查流和关闭后的清理 |
| `packages/playground` | 9 | 建议 playground/ 服务 | 会话创建、切换、预览、执行和错误事件穿过 Python 后端 |
| `packages/recorder` | 9 | 建议 recorder/ + 录制组件资源 | 表单录制、编辑、导出、Python 回放及失败定位 |
| `packages/shared` | 1–5、9 | shared/、shared/env/ | 同一配置和图片比较解析、坐标、序列化、日志与命令输出 |
| `packages/test` | 5 | 建议 test_runner/ | 同项目比对发现、变量、生命周期、自定义节点、调度、错误码和报告 |
| `packages/visualizer` | 5、9 | resources/ 和 core/ 报告工具 | 查看、过滤、历史切换、合并与资源加载 |
| `packages/web-integration` | 4、5、9 | web_integration/、pytest 集成 | 页面/浏览器级 Agent、Playwright/Puppeteer、CDP、Bridge、fixture 与 reporter 使用同一表单和多标签页样例 |
| `packages/webdriver` | 4 | webdriver/ | WebDriver/WDA 会话建立、错误、超时、销毁与恢复 |

## 命令行入口

每个命令从安装后的 Python 发行物启动。允许通过 `pymidscene` 的子命令提供 Python 命名，保留上游命令、参数、默认值、退出码及产物路径的对照。带 `@midscene/` 的名称是同一 bin 文件的上游别名。

| 包 | 上游 bin 名 | 建议 Python 调用 |
| --- | --- | --- |
| `@midscene/android-playground` | `midscene-android-playground`、`@midscene/android-playground` | `pymidscene android playground` |
| `@midscene/android` | `midscene-android` | `pymidscene android` |
| `@midscene/cli` | `midscene` | `pymidscene` |
| `@midscene/computer-playground` | `midscene-computer-playground`、`@midscene/computer-playground` | `pymidscene computer playground` |
| `@midscene/computer` | `midscene-computer` | `pymidscene computer` |
| `@midscene/connect` | `midscene-connect` | `pymidscene connect` |
| `@midscene/harmony-playground` | `midscene-harmony-playground`、`@midscene/harmony-playground` | `pymidscene harmony playground` |
| `@midscene/harmony` | `midscene-harmony` | `pymidscene harmony` |
| `@midscene/ios-playground` | `midscene-ios-playground`、`@midscene/ios-playground` | `pymidscene ios playground` |
| `@midscene/ios` | `midscene-ios` | `pymidscene ios` |
| `@midscene/test` | `midscene-test` | `pymidscene test` |
| `@midscene/web` | `midscene-web` | `pymidscene web` |

验收子命令覆盖旧 YAML 批跑、Test 的 create / nodes / 执行、model 配置检查和连通性、SIWC login / refresh、定位基准的 prepare / run / report / merge / viewer、Connect 服务及各平台动态动作。逐命令保存 `--help`、有效输入和无效输入的输出。动态动作清单按设备实际声明生成。

## Agent 成员逐项迁移

从 `packages/core/src/agent/agent.ts` 的 `Agent` 类提取构造器、公开字段、属性与方法。重载及 getter/setter 按成员合并；下划线内部方法的上层效果随报告与 runner 验收。入口共享同一实现时仍分别核对参数与返回值。

| JS 成员 | Python 入口（含拟新增） | 0.7.0 起点 | 批次 |
| --- | --- | --- | --- |
| `getTestRunnerNodeDefinitions` | `get_test_runner_node_definitions` | 待补入口或适配 | 3 |
| `interface` | `interface` | 核对实例属性与读写语义 | 3 |
| `service` | `service` | 核对实例属性与读写语义 | 3 |
| `dump` | `dump` | 核对实例属性与读写语义 | 5 |
| `reportFile` | `report_file` | 核对实例属性与读写语义 | 5 |
| `reportFileName` | `report_file_name` | 核对实例属性与读写语义 | 5 |
| `taskExecutor` | `task_executor` | 核对实例属性与读写语义 | 3 |
| `opts` | `opts` | 核对实例属性与读写语义 | 3 |
| `dryMode` | `dry_mode` | 核对实例属性与读写语义 | 3 |
| `onTaskStartTip` | `on_task_start_tip` | 核对实例属性与读写语义 | 3 |
| `taskCache` | `task_cache` | 核对实例属性与读写语义 | 3 |
| `onDumpUpdate` | `on_dump_update` | 核对实例属性与读写语义 | 5 |
| `destroyed` | `destroyed` | 核对实例属性与读写语义 | 3 |
| `modelConfigManager` | `model_config_manager` | 核对实例属性与读写语义 | 1 |
| `page` | `page` | 核对实例属性与读写语义 | 3 |
| `constructor` | `__init__` | 已有定义，待对照 | 3 |
| `getActionSpace` | `get_action_space` | 待补入口或适配 | 3–4 |
| `getUIContext` | `get_ui_context` | 待补入口或适配 | 3 |
| `startObserving` | `start_observing` | 待补入口或适配 | 3 |
| `setAIActionContext` | `set_ai_action_context` | 待补入口或适配 | 3 |
| `setAIActContext` | `set_ai_act_context` | 待补入口或适配 | 3 |
| `setAIContext` | `set_ai_context` | 待补入口或适配 | 3 |
| `resetDump` | `reset_dump` | 待补入口或适配 | 5 |
| `finalizeReport` | `finalize_report` | 复用 finish / save_report，核对生命周期 | 5 |
| `appendExecutionDump` | `append_execution_dump` | 待补入口或适配 | 5 |
| `metrics` | `metrics` | 核对实例属性与读写语义 | 3 |
| `dumpDataString` | `dump_data_string` | 待补入口或适配 | 5 |
| `reportHTMLString` | `report_html_string` | 待补入口或适配 | 5 |
| `writeOutActionDumps` | `write_out_action_dumps` | 待补入口或适配 | 5 |
| `flushReport` | `flush_report` | 复用 finish / save_report，核对生命周期 | 5 |
| `wrapActionInActionSpace` | `wrap_action_in_action_space` | 待补入口或适配 | 3–4 |
| `callActionInActionSpace` | `call_action_in_action_space` | 待补入口或适配 | 3–4 |
| `aiTap` | `ai_tap` | 已有定义，待对照 | 3–4 |
| `aiRightClick` | `ai_right_click` | 已有定义，待对照 | 3–4 |
| `aiMiddleClick` | `ai_middle_click` | 待补入口或适配 | 3–4 |
| `aiDoubleClick` | `ai_double_click` | 已有定义，待对照 | 3–4 |
| `aiHover` | `ai_hover` | 已有定义，待对照 | 3–4 |
| `aiInput` | `ai_input` | 已有定义，待对照 | 3–4 |
| `aiKeyboardPress` | `ai_keyboard_press` | 已有定义，待对照 | 3–4 |
| `aiScroll` | `ai_scroll` | 已有定义，待对照 | 3–4 |
| `aiPinch` | `ai_pinch` | 待补入口或适配 | 3–4 |
| `aiLongPress` | `ai_long_press` | 待补入口或适配 | 3–4 |
| `aiClearInput` | `ai_clear_input` | 待补入口或适配 | 3–4 |
| `aiAct` | `ai_act` | 已有定义，待对照 | 3 |
| `runMarkdown` | `run_markdown` | 待补入口或适配 | 5 |
| `runGherkinScenario` | `run_gherkin_scenario` | 待补入口或适配 | 5 |
| `aiAction` | `ai_action` | 已有 ai_act；补别名契约 | 3 |
| `aiQuery` | `ai_query` | 已有定义，待对照 | 2–3 |
| `aiBoolean` | `ai_boolean` | 已有定义，待对照 | 2–3 |
| `aiNumber` | `ai_number` | 已有定义，待对照 | 2–3 |
| `aiString` | `ai_string` | 已有定义，待对照 | 2–3 |
| `aiAsk` | `ai_ask` | 已有定义，待对照 | 2–3 |
| `aiLocate` | `ai_locate` | 已有定义，待对照 | 2–3 |
| `aiAssert` | `ai_assert` | 已有定义，待对照 | 2–3 |
| `aiWaitFor` | `ai_wait_for` | 已有定义，待对照 | 2–3 |
| `ai` | `ai` | 已有 ai_act；补别名契约 | 3 |
| `runYaml` | `run_yaml` | 待补入口或适配 | 5 |
| `evaluateJavaScript` | `evaluate_java_script` | 待补入口或适配 | 3–4 |
| `addDumpUpdateListener` | `add_dump_update_listener` | 待补入口或适配 | 5 |
| `removeDumpUpdateListener` | `remove_dump_update_listener` | 待补入口或适配 | 5 |
| `clearDumpUpdateListeners` | `clear_dump_update_listeners` | 待补入口或适配 | 5 |
| `addProgressListener` | `add_progress_listener` | 待补入口或适配 | 3 |
| `removeProgressListener` | `remove_progress_listener` | 待补入口或适配 | 3 |
| `clearProgressListeners` | `clear_progress_listeners` | 待补入口或适配 | 3 |
| `destroy` | `destroy` | 复用 finish / save_report，核对生命周期 | 3 |
| `sleep` | `sleep` | 待补入口或适配 | 3 |
| `recordToReport` | `record_to_report` | 待补入口或适配 | 5 |
| `recordErrorToReport` | `record_error_to_report` | 待补入口或适配 | 5 |
| `logScreenshot` | `log_screenshot` | 待补入口或适配 | 5 |
| `freezePageContext` | `freeze_page_context` | 待补入口或适配 | 3 |
| `unfreezePageContext` | `unfreeze_page_context` | 待补入口或适配 | 3 |
| `flushCache` | `flush_cache` | 已有定义，待对照 | 3 |

## 环境变量和模型家族

下表取自 `packages/shared/src/env/types.ts` 的 `ALL_ENV_KEYS`，展开嵌套数组并去重。各行应核对值类型、默认值、旧名、覆盖顺序、错误与实际请求。从 Python `shared/env/constants.py` 中匹配同值常量只用于确定起点。UNUSED 类用例验证上游的弃用行为。

| 组 | 0.7.0 有同值常量 | 其余上游键 |
| --- | --- | --- |
| `UNUSED_ENV_KEYS`  | — | `MIDSCENE_DANGEROUSLY_PRINT_ALL_CONFIG` |
| `BASIC_ENV_KEYS`  | `MIDSCENE_DEBUG_MODE`、`MIDSCENE_RUN_DIR` | `MIDSCENE_DEBUG_MODEL_PROFILE`、`MIDSCENE_DEBUG_MODEL_RESPONSE`、`MIDSCENE_RECORD_MODEL_CALL` |
| `BOOLEAN_ENV_KEYS`  | `MIDSCENE_CACHE`、`MIDSCENE_LANGSMITH_DEBUG`、`MIDSCENE_LANGFUSE_DEBUG` | `MIDSCENE_REPORT_QUIET` |
| `NUMBER_ENV_KEYS`  | `MIDSCENE_CACHE_MAX_FILENAME_LENGTH`、`MIDSCENE_REPLANNING_CYCLE_LIMIT` | — |
| `STRING_ENV_KEYS`  | `MIDSCENE_ADB_PATH`、`MIDSCENE_ADB_REMOTE_HOST`、`MIDSCENE_ADB_REMOTE_PORT`、`MIDSCENE_ANDROID_IME_STRATEGY`、`MIDSCENE_REPORT_TAG_NAME`、`MIDSCENE_PREFERRED_LANGUAGE` | `MIDSCENE_ANDROID_SCREENSHOT_STRATEGY`、`MIDSCENE_IOS_DEVICE_UDID`、`MIDSCENE_IOS_SIMULATOR_UDID`、`MATCH_BY_POSITION`、`MIDSCENE_CHROME_PATH`、`MIDSCENE_MCP_CHROME_PATH`、`DOCKER_CONTAINER` |
| `MODEL_ENV_KEYS` default / 旧名 | `MIDSCENE_MODEL_NAME`、`MIDSCENE_MODEL_INIT_CONFIG_JSON`、`MIDSCENE_MODEL_API_KEY`、`MIDSCENE_MODEL_BASE_URL`、`MIDSCENE_MODEL_SOCKS_PROXY`、`MIDSCENE_MODEL_HTTP_PROXY`、`MIDSCENE_MODEL_TIMEOUT`、`MIDSCENE_MODEL_TEMPERATURE`、`MIDSCENE_MODEL_RETRY_COUNT`、`MIDSCENE_MODEL_RETRY_INTERVAL`、`MIDSCENE_USE_VLM_UI_TARS`、`MIDSCENE_USE_QWEN_VL`、`MIDSCENE_USE_QWEN3_VL`、`MIDSCENE_USE_DOUBAO_VISION`、`MIDSCENE_USE_GEMINI`、`OPENAI_API_KEY`、`OPENAI_BASE_URL`、`MIDSCENE_OPENAI_INIT_CONFIG_JSON`、`MIDSCENE_OPENAI_HTTP_PROXY`、`MIDSCENE_OPENAI_SOCKS_PROXY`、`MIDSCENE_MODEL_FAMILY` | `MIDSCENE_MODEL_AUTH_MODE`、`MIDSCENE_MODEL_STREAM_MODE`、`MIDSCENE_MODEL_EXTRA_BODY_JSON`、`MIDSCENE_MODEL_ENDPOINT`、`MIDSCENE_MODEL_REASONING_EFFORT`、`MIDSCENE_MODEL_REASONING_ENABLED`、`MIDSCENE_MODEL_REASONING_BUDGET`、`MIDSCENE_MODEL_PROTOCOL`、`MIDSCENE_MODEL_RESPONSE_FORMAT`、`MIDSCENE_USE_VL_MODEL` |
| `MODEL_ENV_KEYS` locate | — | `MIDSCENE_LOCATE_MODEL_AUTH_MODE`、`MIDSCENE_LOCATE_MODEL_STREAM_MODE`、`MIDSCENE_LOCATE_MODEL_NAME`、`MIDSCENE_LOCATE_MODEL_SOCKS_PROXY`、`MIDSCENE_LOCATE_MODEL_HTTP_PROXY`、`MIDSCENE_LOCATE_MODEL_BASE_URL`、`MIDSCENE_LOCATE_MODEL_ENDPOINT`、`MIDSCENE_LOCATE_MODEL_API_KEY`、`MIDSCENE_LOCATE_MODEL_INIT_CONFIG_JSON`、`MIDSCENE_LOCATE_MODEL_EXTRA_BODY_JSON`、`MIDSCENE_LOCATE_MODEL_TIMEOUT`、`MIDSCENE_LOCATE_MODEL_TEMPERATURE`、`MIDSCENE_LOCATE_MODEL_RETRY_COUNT`、`MIDSCENE_LOCATE_MODEL_RETRY_INTERVAL`、`MIDSCENE_LOCATE_MODEL_FAMILY`、`MIDSCENE_LOCATE_MODEL_REASONING_EFFORT`、`MIDSCENE_LOCATE_MODEL_REASONING_ENABLED`、`MIDSCENE_LOCATE_MODEL_REASONING_BUDGET`、`MIDSCENE_LOCATE_MODEL_PROTOCOL`、`MIDSCENE_LOCATE_MODEL_RESPONSE_FORMAT` |
| `MODEL_ENV_KEYS` insight | `MIDSCENE_INSIGHT_MODEL_NAME`、`MIDSCENE_INSIGHT_MODEL_SOCKS_PROXY`、`MIDSCENE_INSIGHT_MODEL_HTTP_PROXY`、`MIDSCENE_INSIGHT_MODEL_BASE_URL`、`MIDSCENE_INSIGHT_MODEL_API_KEY`、`MIDSCENE_INSIGHT_MODEL_INIT_CONFIG_JSON`、`MIDSCENE_INSIGHT_MODEL_TIMEOUT`、`MIDSCENE_INSIGHT_MODEL_TEMPERATURE`、`MIDSCENE_INSIGHT_MODEL_RETRY_COUNT`、`MIDSCENE_INSIGHT_MODEL_RETRY_INTERVAL`、`MIDSCENE_INSIGHT_MODEL_FAMILY` | `MIDSCENE_INSIGHT_MODEL_AUTH_MODE`、`MIDSCENE_INSIGHT_MODEL_STREAM_MODE`、`MIDSCENE_INSIGHT_MODEL_ENDPOINT`、`MIDSCENE_INSIGHT_MODEL_EXTRA_BODY_JSON`、`MIDSCENE_INSIGHT_MODEL_REASONING_EFFORT`、`MIDSCENE_INSIGHT_MODEL_REASONING_ENABLED`、`MIDSCENE_INSIGHT_MODEL_REASONING_BUDGET`、`MIDSCENE_INSIGHT_MODEL_PROTOCOL`、`MIDSCENE_INSIGHT_MODEL_RESPONSE_FORMAT` |
| `MODEL_ENV_KEYS` planning | `MIDSCENE_PLANNING_MODEL_NAME`、`MIDSCENE_PLANNING_MODEL_SOCKS_PROXY`、`MIDSCENE_PLANNING_MODEL_HTTP_PROXY`、`MIDSCENE_PLANNING_MODEL_BASE_URL`、`MIDSCENE_PLANNING_MODEL_API_KEY`、`MIDSCENE_PLANNING_MODEL_INIT_CONFIG_JSON`、`MIDSCENE_PLANNING_MODEL_TIMEOUT`、`MIDSCENE_PLANNING_MODEL_TEMPERATURE`、`MIDSCENE_PLANNING_MODEL_RETRY_COUNT`、`MIDSCENE_PLANNING_MODEL_RETRY_INTERVAL`、`MIDSCENE_PLANNING_MODEL_FAMILY` | `MIDSCENE_PLANNING_MODEL_AUTH_MODE`、`MIDSCENE_PLANNING_MODEL_STREAM_MODE`、`MIDSCENE_PLANNING_MODEL_ENDPOINT`、`MIDSCENE_PLANNING_MODEL_EXTRA_BODY_JSON`、`MIDSCENE_PLANNING_MODEL_REASONING_EFFORT`、`MIDSCENE_PLANNING_MODEL_REASONING_ENABLED`、`MIDSCENE_PLANNING_MODEL_REASONING_BUDGET`、`MIDSCENE_PLANNING_MODEL_PROTOCOL`、`MIDSCENE_PLANNING_MODEL_RESPONSE_FORMAT` |

另在包和应用 `src/` 中发现下列直接读取的 `MIDSCENE_*` 变量。按运行时、Studio 测试、开发启动器分别验证。构建时或间接读取的值在各平台及发行物验收时继续核对。

`MIDSCENE_COMPUTER_HEADLESS_LINUX`、`MIDSCENE_CONNECT_TOKEN`、`MIDSCENE_CONNECT_URL`、`MIDSCENE_DEBUG_LOG_JSON`、`MIDSCENE_GROUNDING_EVALUATION_CONFIG`、`MIDSCENE_PLAYGROUND_HOST`、`MIDSCENE_SCRCPY_HOST`、`MIDSCENE_STUDIO_CDP_PORT`、`MIDSCENE_STUDIO_E2E_TEST`、`MIDSCENE_STUDIO_RENDERER_URL`、`MIDSCENE_STUDIO_SMOKE_TEST`。

`MODEL_FAMILY_VALUES` 中的每个名字各建一条适配器用例，另测不传 family 时的默认适配器。各家族按 registry 实际支持的任务验证通路、回退或错误。

`jev`、`ant-ling`、`step`、`doubao-vision`、`doubao-seed`、`gemini`、`qwen2.5-vl`、`qwen3-vl`、`qwen3`、`qwen3.5`、`qwen3.6`、`qwen4`、`vlm-ui-tars`、`vlm-ui-tars-doubao`、`vlm-ui-tars-doubao-1.5`、`glm-v`、`auto-glm`、`auto-glm-multilingual`、`gpt-5`、`gpt-6`、`deepseek`、`tencent-hy`、`kimi`、`kimi3`、`xiaomi-mimo`。

## 脚本、节点与 Schema

下列为从节点定义源码提取的静态名称。`javascript`、`aiDragAndDrop`、`action` 保留注册别名。基类节点会与平台节点组合；设备动作、自定义节点、命名空间及 runner 自带 `wait` 另外从官方 `midscene-test nodes` 生成的项目规范比对。

| 入口来源 | 注册名称 |
| --- | --- |
| `packages/core/src/agent/test-runner-nodes.ts` | `aiAct`、`aiTap`、`aiAssert`、`setAIContext`、`aiHover`、`aiDoubleClick`、`aiRightClick`、`aiMiddleClick`、`aiClearInput`、`aiInput`、`aiKeyboardPress`、`aiScroll`、`aiPinch`、`aiLongPress`、`aiDragAndDrop`、`aiLocate`、`aiQuery`、`aiWaitFor`、`javascript`、`runGherkinScenario`、`action`、`recordToReport`、`sleep`、`observe`、`aiBoolean`、`aiNumber`、`aiString`、`aiAsk` |
| `packages/web-integration/src/common/test-runner/nodes.ts` | `gotoUrl`、`setCookies`、`clearCookies`、`setViewportSize` |
| `packages/android/src/test-runner-nodes.ts` | `launch`、`terminate`、`runAdbShell`、`back`、`home`、`recentApps` |
| `packages/ios/src/test-runner-nodes.ts` | `launch`、`terminate`、`runWdaRequest`、`home`、`appSwitcher` |
| `packages/harmony/src/test-runner-nodes.ts` | `launch`、`terminate`、`runHdcShell`、`back`、`home`、`recentApps` |
| `packages/core/src/yaml/test-runner-nodes.ts` | `Finalize`、`runAdbShell`、`legacyAction`、`legacyValidationError`；另复用 common 定义并替换旧输入 schema |

旧 YAML 的字段按 `packages/core/src/yaml.ts` 接口直接声明列出。继承、交叉类型、可选项、默认值和别名在用例中展开，尤其是各平台设备 options。新版 Test 的 `cases/steps`、workflow、项目与自定义节点走独立 parser。

| 旧 YAML 接口 | 直接声明的字段 |
| --- | --- |
| `MidsceneYamlScript` | `target`、`page`、`browser`、`web`、`android`、`ios`、`harmony`、`computer`、`interface`、`config`、`agent`、`tasks` |
| `MidsceneYamlTask` | `name`、`flow`、`continueOnError` |
| `MidsceneYamlScriptConfig` | `output`、`unstableLogContent` |
| `MidsceneYamlScriptEnvGeneralInterface` | `module`、`export`、`param` |
| `MidsceneYamlScriptWebEnv` | `mode`、`serve`、`url`、`userAgent`、`acceptInsecureCerts`、`viewportWidth`、`viewportHeight`、`deviceScaleFactor`、`waitForNetworkIdle`、`cookie`、`extraHTTPHeaders`、`forceSameTabNavigation`、`autoFollowNewPage`、`downloadPath`、`chromeArgs`、`bridgeMode`、`closeNewTabsAfterDisconnect`、`cdpEndpoint` |
| `MidsceneYamlScriptAndroidEnv` | `deviceId`、`launch` |
| `MidsceneYamlScriptIOSEnv` | `launch` |
| `MidsceneYamlScriptHarmonyEnv` | `deviceId`、`launch`、`appNameMapping` |
| `MidsceneYamlScriptComputerEnv` | `displayId` |
| `MidsceneYamlFlowItemAIAction` | `aiAction`、`ai`、`aiAct`、`instruction`、`aiActionProgressTips`、`cacheable` |
| `MidsceneYamlFlowItemAIAssert` | `aiAssert`、`errorMessage`、`name` |
| `MidsceneYamlFlowItemAIWaitFor` | `aiWaitFor`、`timeout` |
| `MidsceneYamlFlowItemRunGherkinScenario` | `runGherkinScenario` |
| `MidsceneYamlFlowItemEvaluateJavaScript` | `javascript`、`name` |
| `MidsceneYamlFlowItemSleep` | `sleep` |
| `MidsceneYamlFlowItemLogScreenshot` | `logScreenshot`、`recordToReport`、`content` |
| `MidsceneYamlConfig` | `target`、`concurrent`、`continueOnError`、`retry`、`summary`、`shareBrowserContext`、`reusePage`、`setup`、`files`、`headed`、`keepWindow`、`dotenvOverride`、`dotenvDebug` |
| `MidsceneYamlConfigOutput` | `format`、`path` |
| `MidsceneYamlConfigAttempt` | `attempt`、`success`、`output`、`report`、`error`、`duration`、`resultType`、`executionRecordPath`、`executionRecordFallback`、`publicationErrors`、`observerErrors`、`infrastructureErrors` |
| `MidsceneYamlConfigResult` | `file`、`success`、`executed`、`output`、`report`、`retryReport`、`attempts`、`executionRecordPath`、`executionRecordFallback`、`publicationErrors`、`observerErrors`、`infrastructureErrors`、`error`、`duration`、`resultType` |
| `MidsceneYamlScriptAgentOpt`（Pick） | `testId`、`groupName`、`groupDescription`、`generateReport`、`outputFormat`、`persistExecutionDump`、`autoPrintReportMsg`、`reportFileName`、`replanningCycleLimit`、`aiContexts`、`aiActContext`、`aiActionContext`、`cache`、`screenshotShrinkFactor` |

## 导出子路径和符号索引

按目标提交的包清单读取 `exports`，无 `exports` 而有 `main` 的包登记默认入口。以下覆盖 89 条入口声明（含元数据、通配符和 `main` 回退）。从对应源码的 TypeScript 导出语句展开仓库内重导出；包含类型、运行时值和别名。类成员、重载、条件导出、打包转换和动态属性在阶段 0 用已发布声明及最小导入样例复核。各包的 Python 落点、批次、验收要求见首表。

每个可调用符号使用独立的测试参数 ID；类型只导出时通过构造、校验与序列化样例验收；内部导出随调用它的 Python 子系统跑通。前端组件用可见行为和协议测试，构建辅助文件用安装与产物可用性验收。

### @midscene/android-playground

- `.`　`packages/android-playground/src/index.ts`
  `AndroidPlatformOptions`、`ScrcpyServer`、`androidPlaygroundPlatform`。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/android

- `.`　`packages/android/src/index.ts`
  `AndroidAgent`、`AndroidAgentOpt`、`AndroidConnectedDevice`、`AndroidDevice`、`AndroidMidsceneTools`、`LaunchNodeInput`、`ResolveScrcpyAdbBackend`、`RunAdbShellNodeInput`、`RunAdbShellOpt`、`ScrcpyAdbBackend`、`ScrcpyDeviceAdapter`、`ScrcpyStatus`、`TerminateNodeInput`、`agentFromAdbDevice`、
  `androidAgentTestRunnerNodeDefinitions`、`getConnectedDevices`、`getConnectedDevicesWithDetails`、`launchInputSchema`、`overrideAIConfig`、`resolveExternalResourcePath`、`runAdbShellInputSchema`、`runAdbShellOptionsInputSchema`、`terminateInputSchema`。
- `./test`　`packages/android/src/test-runner-nodes.ts`
  `LaunchNodeInput`、`RunAdbShellNodeInput`、`TerminateNodeInput`、`androidAgentTestRunnerNodeDefinitions`、`launchInputSchema`、`runAdbShellInputSchema`、`runAdbShellOptionsInputSchema`、`terminateInputSchema`。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/benchmark-grounding

- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/cli

- `.`　`packages/cli/src/index.ts`，验证加载副作用和命令执行。
- `./framework`　`packages/cli/src/framework/index.ts`
  `CreateRstestYamlProjectOptions`、`DefineYamlBatchTestOptions`、`DefineYamlCaseTestOptions`、`FrameworkTestCommandOptions`、`GeneratedRstestYamlModule`、`GeneratedRstestYamlProject`、`GeneratedYamlTestCase`、`RstestYamlCaseOptions`、`RunRstestYamlProjectOptions`、`RunYamlBatchInRstestOptions`、`RunYamlCaseOptions`、`RunYamlCaseResult`、`WebYamlRuntimeOptions`、`createRstestYamlProject`、
  `createYamlCaseFailure`、`createYamlCaseResult`、`defineYamlBatchTest`、`defineYamlCaseTest`、`getYamlPlayerFailure`、`resolveRstestCoreImportPath`、`resolveTestName`、`runFrameworkTestConfig`、`runRstestYamlProject`、`runYamlBatchInRstest`、`runYamlCase`、`runYamlCaseResult`。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。
- `./*`　见下列通配符展开规则。

### @midscene/computer-linux

- `.`　`packages/computer-linux/src/index.ts`
  `BaseComputerAgentOpt`、`ComputerAgent`、`ComputerAgentOpt`、`ComputerDevice`、`ComputerDeviceOpt`、`ComputerInterface`、`ComputerMidsceneTools`、`DisplayInfo`、`HelperProcessRDPBackendClient`、`LocalComputerAgentOpt`、`RDPBackendClient`、`RDPComputerAgentOpt`、`RDPConnectionConfig`、`RDPConnectionInfo`、
  `RDPDevice`、`RDPDeviceOpt`、`RDPHelperEnvelope`、`RDPHelperRequest`、`RDPHelperResponse`、`RDPMouseButton`、`RDPMouseButtonAction`、`RDPProtocolRequest`、`RDPProtocolResponse`、`RDPScrollDirection`、`RDPSecurityProtocol`、`UnsupportedRDPBackendClient`、`agentForComputer`、`agentForRDPComputer`、
  `agentFromComputer`、`checkAccessibilityPermission`、`checkComputerEnvironment`、`checkScreenRecordingPermission`、`checkXvfbInstalled`、`createDefaultRDPBackendClient`、`getConnectedDisplays`、`needsXvfb`、`overrideAIConfig`、`version`。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/computer-mac

- `.`　`packages/computer-mac/src/index.ts`
  `BaseComputerAgentOpt`、`ComputerAgent`、`ComputerAgentOpt`、`ComputerDevice`、`ComputerDeviceOpt`、`ComputerInterface`、`ComputerMidsceneTools`、`DisplayInfo`、`HelperProcessRDPBackendClient`、`LocalComputerAgentOpt`、`RDPBackendClient`、`RDPComputerAgentOpt`、`RDPConnectionConfig`、`RDPConnectionInfo`、
  `RDPDevice`、`RDPDeviceOpt`、`RDPHelperEnvelope`、`RDPHelperRequest`、`RDPHelperResponse`、`RDPMouseButton`、`RDPMouseButtonAction`、`RDPProtocolRequest`、`RDPProtocolResponse`、`RDPScrollDirection`、`RDPSecurityProtocol`、`UnsupportedRDPBackendClient`、`agentForComputer`、`agentForRDPComputer`、
  `agentFromComputer`、`checkAccessibilityPermission`、`checkComputerEnvironment`、`checkScreenRecordingPermission`、`checkXvfbInstalled`、`createDefaultRDPBackendClient`、`getConnectedDisplays`、`needsXvfb`、`overrideAIConfig`、`version`。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/computer-playground

- `.`　`packages/computer-playground/src/index.ts`
  `BrowserWindowController`、`ComputerPlatformOptions`、`computerPlaygroundPlatform`。

### @midscene/computer-win

- `.`　`packages/computer-win/src/index.ts`
  `BaseComputerAgentOpt`、`ComputerAgent`、`ComputerAgentOpt`、`ComputerDevice`、`ComputerDeviceOpt`、`ComputerInterface`、`ComputerMidsceneTools`、`DisplayInfo`、`HelperProcessRDPBackendClient`、`LocalComputerAgentOpt`、`RDPBackendClient`、`RDPComputerAgentOpt`、`RDPConnectionConfig`、`RDPConnectionInfo`、
  `RDPDevice`、`RDPDeviceOpt`、`RDPHelperEnvelope`、`RDPHelperRequest`、`RDPHelperResponse`、`RDPMouseButton`、`RDPMouseButtonAction`、`RDPProtocolRequest`、`RDPProtocolResponse`、`RDPScrollDirection`、`RDPSecurityProtocol`、`UnsupportedRDPBackendClient`、`agentForComputer`、`agentForRDPComputer`、
  `agentFromComputer`、`checkAccessibilityPermission`、`checkComputerEnvironment`、`checkScreenRecordingPermission`、`checkXvfbInstalled`、`createDefaultRDPBackendClient`、`getConnectedDisplays`、`needsXvfb`、`overrideAIConfig`、`version`。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/computer

- `.`　`packages/computer/src/index.ts`
  `BaseComputerAgentOpt`、`ComputerAgent`、`ComputerAgentOpt`、`ComputerDevice`、`ComputerDeviceOpt`、`ComputerInterface`、`ComputerMidsceneTools`、`DisplayInfo`、`HelperProcessRDPBackendClient`、`LocalComputerAgentOpt`、`RDPBackendClient`、`RDPComputerAgentOpt`、`RDPConnectionConfig`、`RDPConnectionInfo`、
  `RDPDevice`、`RDPDeviceOpt`、`RDPHelperEnvelope`、`RDPHelperRequest`、`RDPHelperResponse`、`RDPMouseButton`、`RDPMouseButtonAction`、`RDPProtocolRequest`、`RDPProtocolResponse`、`RDPScrollDirection`、`RDPSecurityProtocol`、`UnsupportedRDPBackendClient`、`agentForComputer`、`agentForRDPComputer`、
  `agentFromComputer`、`checkAccessibilityPermission`、`checkComputerEnvironment`、`checkScreenRecordingPermission`、`checkXvfbInstalled`、`createDefaultRDPBackendClient`、`getConnectedDisplays`、`needsXvfb`、`overrideAIConfig`、`version`。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/connect

- `.`　`packages/connect/src/index.ts`
  `AgentOverConnectProtocolOptions`、`ConnectClient`、`ConnectDevice`、`ConnectError`、`ConnectInfo`、`ConnectTarget`、`CustomAction`、`DEFAULT_CONNECT_PORT`、`DeviceConnection`、`DeviceDefinition`、`LOCATE_KEYWORD`、`LocatedElement`、`ObjectParamSchema`、`PROTOCOL_VERSION`、
  `ParamSchema`、`PointerType`、`RemoteDevice`、`ScreenSize`、`agentOverConnectProtocol`、`defineDevice`、`resolveConnectTarget`。
- `./server`　`packages/connect/src/server.ts`
  `ConnectDevice`、`ConnectHandlerOptions`、`ConnectInfo`、`CustomAction`、`DEFAULT_CONNECT_PORT`、`DeviceConnection`、`DeviceDefinition`、`ServeOptions`、`createConnectHandler`、`serveDevice`。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/core

- `.`　`packages/core/src/index.ts`
  `AIAssertionResponse`、`AIDataExtractionResponse`、`AIDescribeElementResponse`、`AIElementLocateResponse`、`AISectionLocatorResponse`、`AISingleElementResponseByPosition`、`AIUsageInfo`、`ActionParam`、`ActionReadyContext`、`ActionReturn`、`ActionScrollParam`、`Agent`、`AgentAIContextKey`、`AgentAIContexts`、
  `AgentAssertOpt`、`AgentAssertResult`、`AgentDescribeElementAtPointResult`、`AgentOpt`、`AgentProgressEvent`、`AgentProgressListener`、`AgentWaitForOpt`、`AiActEffort`、`AiActOptions`、`AiActProgressAction`、`AiActProgressData`、`AiActProgressPhase`、`AiApiName`、`AiLocateElement`、
  `AssembleTestRunReportOptions`、`AssertOptions`、`BaseAgentParserOpt`、`BaseElement`、`Bbox`、`Cache`、`CacheConfig`、`CodeGenerationChunk`、`Color`、`ConnectivityCheckResultItem`、`ConnectivityTestConfig`、`ConnectivityTestResult`、`ConsumeReportFileAction`、`CreateOpenAIClientFn`、
  `DeepThinkOption`、`DerivedTaskStatus`、`DescribeElementAtPointOptions`、`DescribeElementCoordinateSpace`、`DetailedLocateParam`、`DeviceAction`、`DumpMeta`、`ElementById`、`ElementCacheFeature`、`ElementDescriberRuntime`、`ElementTreeNode`、`EnsureObject`、`ExecutionDump`、`ExecutionMarkdownOptions`、
  `ExecutionMarkdownResult`、`ExecutionRecorderItem`、`ExecutionTask`、`ExecutionTaskAction`、`ExecutionTaskActionApply`、`ExecutionTaskApply`、`ExecutionTaskHitBy`、`ExecutionTaskInsightAssertion`、`ExecutionTaskInsightAssertionApply`、`ExecutionTaskInsightAssertionParam`、`ExecutionTaskInsightDump`、`ExecutionTaskInsightLocate`、`ExecutionTaskInsightLocateApply`、`ExecutionTaskInsightLocateOutput`、
  `ExecutionTaskInsightQuery`、`ExecutionTaskInsightQueryApply`、`ExecutionTaskInsightQueryOutput`、`ExecutionTaskInsightQueryParam`、`ExecutionTaskLog`、`ExecutionTaskLogApply`、`ExecutionTaskPlanning`、`ExecutionTaskPlanningApply`、`ExecutionTaskPlanningDump`、`ExecutionTaskPlanningLocate`、`ExecutionTaskPlanningLocateApply`、`ExecutionTaskPlanningLocateOutput`、`ExecutionTaskPlanningParam`、`ExecutionTaskProgressOptions`、
  `ExecutionTaskReturn`、`ExecutionTaskType`、`ExecutorContext`、`ExportReportArtifactOptions`、`FreeFn`、`GherkinStepKeyword`、`GroupMeta`、`GroupedActionDump`、`IExecutionDump`、`IGroupedActionDump`、`IReportActionDump`、`IReportGenerator`、`ImageUrlRef`、`IndexedTestRunReportSource`、
  `InsightAPI`、`InterfaceType`、`LiteUISection`、`LocateOption`、`LocateResult`、`LocateResultBbox`、`LocateResultElement`、`LocateResultPoint`、`LocateResultWithDump`、`LocateValidatorResult`、`LocatorValidatorOption`、`LongPressParam`、`MIDSCENE_MODEL_NAME`、`MarkdownAttachment`、
  `MergeReportFilesOptions`、`MergeReportFilesResult`、`MidsceneUsageMetrics`、`MidsceneYamlConfig`、`MidsceneYamlConfigAttempt`、`MidsceneYamlConfigOutput`、`MidsceneYamlConfigResult`、`MidsceneYamlConfigResultType`、`MidsceneYamlFlowItem`、`MidsceneYamlFlowItemAIAction`、`MidsceneYamlFlowItemAIAssert`、`MidsceneYamlFlowItemAIWaitFor`、`MidsceneYamlFlowItemEvaluateJavaScript`、`MidsceneYamlFlowItemLogScreenshot`、
  `MidsceneYamlFlowItemRunGherkinScenario`、`MidsceneYamlFlowItemSleep`、`MidsceneYamlScript`、`MidsceneYamlScriptAgentOpt`、`MidsceneYamlScriptAndroidEnv`、`MidsceneYamlScriptComputerEnv`、`MidsceneYamlScriptConfig`、`MidsceneYamlScriptEnv`、`MidsceneYamlScriptEnvGeneralInterface`、`MidsceneYamlScriptHarmonyEnv`、`MidsceneYamlScriptIOSEnv`、`MidsceneYamlScriptWebEnv`、`MidsceneYamlTargetConfig`、`MidsceneYamlTargetKey`、
  `MidsceneYamlTask`、`ModelBrief`、`ObservationAssertOptions`、`ObservationQueryOptions`、`OnTaskStartTip`、`PartialServiceDumpFromSDK`、`PixelBbox`、`PlanningAIResponse`、`PlanningAction`、`PlanningActionParamError`、`PlanningActionParamSleep`、`PlanningActionParamWaitFor`、`PlaywrightParserOpt`、`Point`、
  `PointSchema`、`PullParam`、`PuppeteerParserOpt`、`QueryOptions`、`RawAssistantOutput`、`RawResponsePlanningAIResponse`、`RecordToReportOptions`、`RecordToReportScreenshot`、`Rect`、`RectSchema`、`ReportActionDump`、`ReportAttributes`、`ReportCliCommandDefinition`、`ReportCliCommandEntry`、
  `ReportDumpWithAttributes`、`ReportFileAttributes`、`ReportFileToMarkdownOptions`、`ReportFileWithAttributes`、`ReportGenerator`、`ReportImageStore`、`ReportMarkdownOptions`、`ReportMarkdownResult`、`ReportMergingTool`、`ReportMeta`、`RestoredScreenshotReference`、`RunGherkinScenarioOptions`、`ScreenshotItem`、`ScreenshotMode`、
  `ScreenshotRef`、`ScreenshotStore`、`ScriptPlayerStatusValue`、`ScriptPlayerTaskStatus`、`ScrollParam`、`ScrollType`、`SerializedError`、`Service`、`ServiceAction`、`ServiceAssertionResponse`、`ServiceDump`、`ServiceError`、`ServiceExtractOption`、`ServiceExtractParam`、
  `ServiceExtractResult`、`ServiceResultBase`、`ServiceTaskInfo`、`Size`、`SizeSchema`、`SplitReportFileOptions`、`StoredImageRef`、`StoredImageReferenceResolver`、`StreamingAIResponse`、`StreamingCallback`、`StreamingCodeGenerationOptions`、`SubGoal`、`SubGoalStatus`、`TEST_RUN_REPORT_SCRIPT_TYPE`、
  `TMultimodalPrompt`、`TMultimodalPromptSchema`、`TUserPrompt`、`TUserPromptSchema`、`TaskRunner`、`TaskStatusFields`、`TestRunCaseHealthStatus`、`TestRunHealth`、`TestRunHealthAttempt`、`TestRunHealthCase`、`TestRunReportAgentDetail`、`TestRunReportAssembler`、`TestRunReportAttempt`、`TestRunReportCase`、
  `TestRunReportCasePlan`、`TestRunReportCaseStatus`、`TestRunReportCleanup`、`TestRunReportCollectionError`、`TestRunReportDiagnostic`、`TestRunReportDocument`、`TestRunReportDocumentPlan`、`TestRunReportDump`、`TestRunReportError`、`TestRunReportHostError`、`TestRunReportMetrics`、`TestRunReportOperationEvent`、`TestRunReportOperationReference`、`TestRunReportPhaseResult`、
  `TestRunReportPlannedStep`、`TestRunReportProject`、`TestRunReportProjectLifecycle`、`TestRunReportRetryDecision`、`TestRunReportRunStatus`、`TestRunReportSnapshotCollection`、`TestRunReportSource`、`TestRunReportSourceIndex`、`TestRunReportStep`、`TestRunReportStepPhase`、`TestRunReportSummary`、`TestRunReportValue`、`TestStatus`、`ThinkingLevel`、
  `UIContext`、`UIObservation`、`UIObserver`、`UIObserverOption`、`UITreeSnapshot`、`UiNode`、`UsageBucket`、`VerifyElementDescriptionAtPointOptions`、`WaitForActionReady`、`WebElementInfo`、`aiActProgressScope`、`calculateTestRunHealth`、`classifyTestRunCase`、`collectDedupedExecutions`、
  `createAgent`、`createInlineImageResolver`、`createReportCliCommands`、`dedupeExecutionsKeepLatest`、`default`、`deriveCaseStatus`、`deriveTaskStatus`、`describeElementAtPoint`、`escapeContent`、`executionToMarkdown`、`exportReportArtifact`、`generateDumpScriptTag`、`generateImageScriptTag`、`getMidsceneDistanceSchema`、
  `getMidsceneLocationSchema`、`getTaskSearchArea`、`getTaskServiceDump`、`getVersion`、`mergeReportFiles`、`midsceneYamlTargetKeys`、`nullReportGenerator`、`parseDumpScript`、`parseDumpScriptAttributes`、`parseImageScripts`、`reportFileToMarkdown`、`reportToMarkdown`、`restoreImageReferences`、`restoreReportImageReferences`、
  `runConnectivityTest`、`splitReportFile`、`splitReportHtmlByExecution`、`standardPlan`、`unescapeContent`、`verifyElementDescriptionAtPoint`、`verifyLocator`、`z`。
- `./utils`　`packages/core/src/utils.ts`
  `appendFileSync`、`getReportTpl`、`getTmpDir`、`getTmpFile`、`getVersion`、`groupedActionDumpFileExt`、`insertContentBeforeClosingHtml`、`insertScriptBeforeClosingHtml`、`overlapped`、`processCacheConfig`、`replacerForPageObject`、`reportHTMLContent`、`sleep`、`stringifyDumpData`、
  `uploadTestInfoToServer`、`writeDumpReport`、`writeLogFile`。
- `./siwc`　`packages/core/src/siwc.ts`
  `SiwcError`、`SiwcLoginAttempt`、`createSiwcAuthorization`、`exchangeSiwcCode`、`parseSiwcCallback`、`refreshSiwcCredentials`。
- `./ai-model`　`packages/core/src/ai-model/index.ts`
  `AIResponseParseError`、`AiExtractElementInfo`、`AiJudgeOrderSensitive`、`AiLocateElement`、`AiLocateSection`、`ChatCompletionMessageParam`、`ConnectivityCheckResultItem`、`ConnectivityTestConfig`、`ConnectivityTestResult`、`ConversationEntry`、`ConversationHistory`、`ConversationHistoryOptions`、`ConversationMessage`、`MessageContent`、
  `ModelCallMessages`、`ModelRuntime`、`PointSchema`、`RecorderGeneratedMetadata`、`RecorderMarkdownGenerationInput`、`RecorderMetadataGenerationInput`、`RecorderYamlGenerationInput`、`RectSchema`、`SIWC_AUTH_STORAGE_KEY`、`SiwcError`、`SiwcLoginAttempt`、`SizeSchema`、`SubGoal`、`SubGoalStatus`、
  `TMultimodalPrompt`、`TMultimodalPromptSchema`、`TUserPrompt`、`TUserPromptSchema`、`YamlGenerationOptions`、`callAIWithObjectResponse`、`callAIWithStringResponse`、`callGenerativeAI`、`callSystemOneAI`、`convertRecordLogIntoMarkdown`、`createRecorderMarkdownReplayPrompt`、`createSiwcAuthorization`、`dumpActionParam`、`exchangeSiwcCode`、
  `findAllMidsceneLocatorField`、`generatePlaywrightTest`、`generatePlaywrightTestStream`、`generateRecorderMarkdownReplay`、`generateRecorderSessionMetadata`、`generateRecorderYamlTest`、`generateRecorderYamlTestStream`、`generateYamlTest`、`generateYamlTestStream`、`getMidsceneLocationSchema`、`getModelRuntime`、`parseActionParam`、`parseSiwcCallback`、`refreshSiwcCredentials`、
  `runConnectivityTest`、`standardPlan`、`tokenResponseError`、`withSiwcStage`。
- `./tree`　`packages/core/src/tree.ts`
  `descriptionOfTree`、`trimAttributes`、`truncateText`。
- `./device`　`packages/core/src/device/index.ts`
  `AbstractInterface`、`ActionClearInputParam`、`ActionCursorMoveParam`、`ActionDoubleClickParam`、`ActionDragAndDropParam`、`ActionHoverParam`、`ActionInputParam`、`ActionKeyboardPressParam`、`ActionLongPressParam`、`ActionLongPressParamSchema`、`ActionMiddleClickParam`、`ActionPinchParam`、`ActionPinchParamSchema`、`ActionRightClickParam`、
  `ActionScrollParam`、`ActionSleepParam`、`ActionSleepParamSchema`、`ActionSwipeParam`、`ActionSwipeParamSchema`、`ActionTapParam`、`AndroidDeviceInputOpt`、`AndroidDeviceOpt`、`BrowserInputPrimitives`、`ComputerInputPrimitives`、`DeviceAction`、`DeviceFrameRef`、`DeviceFrameSource`、`FileChooserHandler`、
  `FileChooserRegistration`、`HarmonyDeviceInputOpt`、`HarmonyDeviceOpt`、`IOSDeviceInputOpt`、`IOSDeviceOpt`、`InputPrimitiveActionOptions`、`InputPrimitiveMap`、`InputPrimitiveName`、`InputPrimitives`、`InputStrategy`、`KeyboardInputPrimitives`、`LocateResultElement`、`MjpegStreamFrame`、`MjpegStreamHandle`、
  `MjpegStreamOptions`、`MobileInputActionContext`、`MobileInputPrimitives`、`PointerInputPrimitives`、`PointerPoint`、`RegisterFileChooserAcceptParam`、`ResolvedSwipeInputPrimitive`、`ResolvedTextInputOptions`、`ScrollInputPrimitives`、`SequentialTextInputHandlers`、`Size`、`SwipeInputMode`、`SwipeInputPrimitive`、`SystemInputActionConfig`、
  `SystemInputActionOptions`、`SystemInputPrimitives`、`TextInputOptions`、`TouchInputPrimitives`、`actionClearInputParamSchema`、`actionCursorMoveParamSchema`、`actionDoubleClickParamSchema`、`actionDragAndDropParamSchema`、`actionHoverParamSchema`、`actionInputParamSchema`、`actionKeyboardPressParamSchema`、`actionMiddleClickParamSchema`、`actionRightClickParamSchema`、`actionScrollParamSchema`、
  `actionTapParamSchema`、`createDefaultMobileActions`、`defaultSystemInputActions`、`defineAction`、`defineActionClearInput`、`defineActionCursorMove`、`defineActionDoubleClick`、`defineActionDragAndDrop`、`defineActionHover`、`defineActionInput`、`defineActionKeyboardPress`、`defineActionLongPress`、`defineActionMiddleClick`、`defineActionPinch`、
  `defineActionRegisterFileChooserAccept`、`defineActionRightClick`、`defineActionScroll`、`defineActionSleep`、`defineActionSwipe`、`defineActionTap`、`defineActionsFromInputPrimitives`、`getMidsceneLocationSchema`、`inputPrimitiveGroups`、`inputPrimitiveMapOf`、`inputPrimitiveNames`、`inputPrimitivesFromMap`、`inputStrategies`、`normalizeMobileSwipeParam`、
  `normalizePinchParam`、`normalizeSwipeParam`、`registerFileChooserAcceptParamSchema`、`resolveDefaultMobileScroll`、`resolveInputStrategy`、`resolveSwipeInputPrimitive`、`resolveTextInputOptions`、`sendTextSequentially`、`shouldInputSequentially`、`z`。
- `./dump`　`packages/core/src/dump/index.ts`
  `DerivedTaskStatus`、`ImageUrlRef`、`ReportImageStore`、`RestoredScreenshotReference`、`ScreenshotRef`、`ScreenshotStore`、`StoredImageRef`、`StoredImageReferenceResolver`、`TaskStatusFields`、`createInlineImageResolver`、`deriveCaseStatus`、`deriveTaskStatus`、`escapeContent`、`generateDumpScriptTag`、
  `generateImageScriptTag`、`getTaskSearchArea`、`getTaskServiceDump`、`imageFileExtensionForMimeType`、`imageMimeTypeForFileExtension`、`normalizeStoredImageRef`、`parseBase64ImageDataUrl`、`parseDumpScript`、`parseDumpScriptAttributes`、`parseImageScripts`、`resolveImageSource`、`restoreImageReferences`、`restoreReportImageReferences`、`unescapeContent`。
- `./dump/task-service-dump`　`packages/core/src/dump/task-service-dump.ts`
  `getTaskSearchArea`、`getTaskServiceDump`。
- `./agent`　`packages/core/src/agent/index.ts`
  `ActionNodeInput`、`ActionReadyContext`、`Agent`、`AgentAIContextKey`、`AgentAIContexts`、`AgentOpt`、`AgentTestRunnerNodeDefinition`、`AgentTestRunnerNodeExecutionContext`、`AgentTestRunnerNodeProvider`、`AgentTestRunnerNodeResult`、`AiActNodeInput`、`AiActNodeOptions`、`AiActOptions`、`AiApiName`、
  `AiAssertNodeInput`、`AiAssertNodeOptions`、`AiDragAndDropNodeInput`、`AiInputNodeInput`、`AiKeyboardPressNodeInput`、`AiLongPressNodeInput`、`AiPinchNodeInput`、`AiQueryNodeInput`、`AiScrollNodeInput`、`AiTapNodeInput`、`AiTapNodeOptions`、`AiWaitForNodeInput`、`AiWaitForNodeOptions`、`CommonAgentTestRunnerApi`、
  `DefineAgentTestRunnerNodeOptions`、`GherkinStepKeyword`、`InsightNodeInput`、`InsightNodeOptions`、`JavascriptNodeInput`、`LocateCache`、`MidsceneUsageMetrics`、`PlanningCache`、`RecordToReportNodeInput`、`RecordToReportNodeOptions`、`RecordToReportOptions`、`RecordToReportScreenshot`、`RunGherkinScenarioNodeInput`、`RunGherkinScenarioOptions`、
  `TaskCache`、`TaskExecutor`、`UIObservation`、`UIObserver`、`UIObserverOption`、`UsageBucket`、`UserPromptNodeInput`、`WaitForActionReady`、`actionInputSchema`、`aiActInputSchema`、`aiActOptionsInputSchema`、`aiAssertInputSchema`、`aiAssertOptionsInputSchema`、`aiDragAndDropInputSchema`、
  `aiInputInputSchema`、`aiKeyboardPressInputSchema`、`aiLongPressInputSchema`、`aiPinchInputSchema`、`aiQueryInputSchema`、`aiScrollInputSchema`、`aiTapInputSchema`、`aiWaitForInputSchema`、`aiWaitForOptionsInputSchema`、`cacheFileExt`、`commonAgentTestRunnerNodeDefinitions`、`commonContextParser`、`createAgent`、`createAgentTestRunnerNodeDefinition`、
  `extractInsightParam`、`getReportFileName`、`insightInputSchema`、`insightOptionsInputSchema`、`javascriptInputSchema`、`locateOptionsInputSchema`、`locateParamStr`、`paramStr`、`printReportMsg`、`promptImageInputSchema`、`recordToReportInputSchema`、`recordToReportOptionsInputSchema`、`reportScreenshotInputSchema`、`runGherkinScenarioInputSchema`、
  `structuredUserPromptInputSchema`、`taskTitleStr`、`typeStr`、`userPromptInputSchema`。
- `./agent/test`　`packages/core/src/agent/test-runner-nodes.ts`
  `ActionNodeInput`、`AgentTestRunnerNodeDefinition`、`AgentTestRunnerNodeExecutionContext`、`AgentTestRunnerNodeProvider`、`AgentTestRunnerNodeResult`、`AiActNodeInput`、`AiActNodeOptions`、`AiAssertNodeInput`、`AiAssertNodeOptions`、`AiDragAndDropNodeInput`、`AiInputNodeInput`、`AiKeyboardPressNodeInput`、`AiLongPressNodeInput`、`AiPinchNodeInput`、
  `AiQueryNodeInput`、`AiScrollNodeInput`、`AiTapNodeInput`、`AiTapNodeOptions`、`AiWaitForNodeInput`、`AiWaitForNodeOptions`、`CommonAgentTestRunnerApi`、`DefineAgentTestRunnerNodeOptions`、`InsightNodeInput`、`InsightNodeOptions`、`JavascriptNodeInput`、`ObserveNodeInput`、`RecordToReportNodeInput`、`RecordToReportNodeOptions`、
  `RunGherkinScenarioNodeInput`、`SetAIContextNodeInput`、`UserPromptNodeInput`、`actionInputSchema`、`aiActInputSchema`、`aiActOptionsInputSchema`、`aiAssertInputSchema`、`aiAssertOptionsInputSchema`、`aiDragAndDropInputSchema`、`aiInputInputSchema`、`aiKeyboardPressInputSchema`、`aiLongPressInputSchema`、`aiPinchInputSchema`、`aiQueryInputSchema`、
  `aiScrollInputSchema`、`aiTapInputSchema`、`aiWaitForInputSchema`、`aiWaitForOptionsInputSchema`、`commonAgentTestRunnerNodeDefinitions`、`createAgentTestRunnerNodeDefinition`、`insightInputSchema`、`insightOptionsInputSchema`、`javascriptInputSchema`、`locateOptionsInputSchema`、`observeInputSchema`、`promptImageInputSchema`、`recordToReportInputSchema`、`recordToReportOptionsInputSchema`、
  `reportScreenshotInputSchema`、`runGherkinScenarioInputSchema`、`setAIContextInputSchema`、`structuredUserPromptInputSchema`、`userPromptInputSchema`。
- `./yaml`　`packages/core/src/yaml/index.ts`
  `ActionScrollParam`、`DetailedLocateParam`、`FreeFn`、`LocateOption`、`MidsceneYamlConfig`、`MidsceneYamlConfigAttempt`、`MidsceneYamlConfigOutput`、`MidsceneYamlConfigResult`、`MidsceneYamlConfigResultType`、`MidsceneYamlFlowItem`、`MidsceneYamlFlowItemAIAction`、`MidsceneYamlFlowItemAIAssert`、`MidsceneYamlFlowItemAIWaitFor`、`MidsceneYamlFlowItemEvaluateJavaScript`、
  `MidsceneYamlFlowItemLogScreenshot`、`MidsceneYamlFlowItemRunGherkinScenario`、`MidsceneYamlFlowItemSleep`、`MidsceneYamlScript`、`MidsceneYamlScriptAgentOpt`、`MidsceneYamlScriptAndroidEnv`、`MidsceneYamlScriptComputerEnv`、`MidsceneYamlScriptConfig`、`MidsceneYamlScriptEnv`、`MidsceneYamlScriptEnvGeneralInterface`、`MidsceneYamlScriptHarmonyEnv`、`MidsceneYamlScriptIOSEnv`、`MidsceneYamlScriptWebEnv`、`MidsceneYamlTargetConfig`、
  `MidsceneYamlTargetKey`、`MidsceneYamlTask`、`ResolvedWebTarget`、`ScriptPlayer`、`ScriptPlayerStatusValue`、`ScriptPlayerTaskStatus`、`ScrollParam`、`ScrollType`、`ServiceExtractOption`、`WebTargetConfig`、`WebTargetSource`、`buildDetailedLocateParam`、`buildDetailedLocateParamAndRestParams`、`buildYaml`、
  `interpolateEnvVars`、`midsceneYamlTargetKeys`、`parseYamlScript`、`resolveWebTarget`、`resolveYamlOutputConfig`。
- `./report`　`packages/core/src/report.ts`
  `CollectedReportExecutions`、`ExecutionRecorder`、`ExportReportArtifactOptions`、`ReportArtifactStore`、`ReportMergingTool`、`ReportSession`、`SplitReportHtmlOptions`、`SplitReportHtmlResult`、`TestRunReportAssembler`、`calculateTestRunHealth`、`classifyTestRunCase`、`collectDedupedExecutions`、`dedupeExecutionsKeepLatest`、`exportReportArtifact`、
  `isDirectoryModeReport`、`readReportActionDump`、`readReportArtifactManifest`、`readReportArtifactManifestAsync`、`readReportDumpScripts`、`readReportRunnerDump`、`removeReportArtifact`、`splitReportHtmlByExecution`、`streamReportDumpScripts`。
- `./report-stats`　`packages/core/src/report-stats.ts`
  `CollectReportSummaryOptions`、`ReportModelUsageSummary`、`ReportSummary`、`ReportTimingSummary`、`ReportTokenSummary`、`collectReportSummary`。
- `./internal/test-runner`　`packages/core/src/test-runner/index.ts`
  `Awaitable`、`CaseDefinition`、`CaseExecutionContext`、`CaseExecutionError`、`CaseInput`、`CaseNodePhase`、`CaseRunOutcome`、`CaseRunResult`、`CaseRunStatus`、`CaseRunner`、`CaseRunnerOptions`、`CollectedCase`、`CollectedDocumentLifecycle`、`CollectedWorkflowDocument`、
  `CreateDocumentRuntimeOptions`、`DefineNodeOptions`、`DefineNodeWithSchemaOptions`、`DocumentNodePhase`、`DocumentSetupContext`、`DocumentSetupDefinition`、`DuplicateNodeError`、`DurationInput`、`ExecutionProjectDefinition`、`FatalDeviceError`、`FileSetupContext`、`FileSetupDefinition`、`JsonPrimitive`、`JsonValue`、
  `NodeCaseContext`、`NodeDefinition`、`NodeDefinitionError`、`NodeDefinitionWithSchema`、`NodeDocumentContext`、`NodeExecutionContext`、`NodeExecutionError`、`NodeExecutionPhase`、`NodeExecutionReturn`、`NodeInputSchema`、`NodeInputValidationError`、`NodeNotFoundError`、`NodeRegistry`、`NodeReportCollector`、
  `NodeReportTrace`、`NodeResult`、`NodeScopeTeardown`、`NodeScopeTeardownError`、`NodeScopeTeardownResult`、`NormalizedCaseDefinition`、`NormalizedStep`、`NormalizedStepMeta`、`ProjectRuntime`、`ProjectRuntimeOptions`、`ProjectRuntimeResult`、`ProjectSetupContext`、`ProjectSetupDefinition`、`ProjectSetupError`、
  `ProjectTeardown`、`ProjectTeardownContext`、`ProjectTeardownError`、`REPORT_SNAPSHOT_TIMEOUT_MS`、`RESOURCE_CLEANUP_GRACE_MS`、`RESOURCE_RECOVERY_GRACE_MS`、`ResolveNodeForNormalization`、`ResolvedExecutionProject`、`ResourceAdmissionError`、`ResourceCleanupDeferredError`、`RunCollectedCaseOptions`、`RunReportCaseInput`、`RunReportInput`、`RunReportProjectInput`、
  `RunWorkflowDocumentOptions`、`StepExecutionInfo`、`StepInput`、`StepMetaInput`、`StepResultHandler`、`StepRunResult`、`StepStartHandler`、`StepTimeoutError`、`StepValue`、`TestFileSelection`、`TestTagSelection`、`WorkflowDocumentDefinition`、`WorkflowDocumentExecutionError`、`WorkflowDocumentExecutionResult`、
  `WorkflowDocumentFormat`、`WorkflowDocumentRunResult`、`WorkflowDocumentRuntime`、`WorkflowDocumentSource`、`WorkflowError`、`WorkflowErrorOptions`、`WorkflowExecutionFailure`、`WorkflowExecutionProject`、`WorkflowExecutionRecord`、`WorkflowHostError`、`WorkflowLifecycleError`、`WorkflowParseError`、`WorkflowPublicationError`、`WorkflowReportSource`、
  `admitResourceOperation`、`asExecutionError`、`assertResourceAvailable`、`buildTestRunReportDump`、`buildTestRunReportPlan`、`classifyWorkflowDocumentFormat`、`cleanupResources`、`cleanupScopeResources`、`collectTestRunReportMetrics`、`collectTestRunReportSources`、`createCaseRunner`、`createDocumentRuntime`、`createProjectRuntime`、`createResourceScope`、
  `decideRetry`、`defineNode`、`executeStep`、`executionRecordToResult`、`executionRecordsToReportInput`、`getPendingScopeOperations`、`getResourceCleanupCompletion`、`getResourceCleanupSnapshot`、`hasPendingResourceOperation`、`isFatalDeviceError`、`isNodeExecutionError`、`isResourceAdmissionError`、`isResourceRecoveryError`、`isWorkflowError`、
  `linkResourceSignal`、`nativeWorkflowRootKeys`、`normalizeNodeExecutionError`、`normalizeStep`、`normalizeSteps`、`observeResourceOperations`、`phaseResult`、`recordOperation`、`recoverCancelledScopeResources`、`reportPathsFromTeardown`、`retainResourceForScope`、`runCollectedCase`、`runConcurrentJobs`、`runDocumentAttempts`、
  `runWorkflowDocument`、`sanitizeReportError`、`sanitizeReportText`、`sanitizeReportValue`、`serializeWorkflowExecutionRecord`、`serializeWorkflowValue`、`setResourceOperationIdentity`、`sumTestRunReportMetrics`、`trackResourceOperation`、`waitForResourceIdle`、`waitForScopeOperations`。
- `./internal/yaml-runtime`　`packages/core/src/yaml-runtime.ts`
  `collectLegacyYamlDocument`、`enterYamlAction`、`enterYamlExecution`、`getLegacyYamlPlayerState`、`getLegacyYamlResultData`、`isYamlReportEnabled`、`legacyAgentTestRunnerNodeDefinitions`、`parseLegacyYamlScript`、`runInYamlExecutionContext`。
- `./skill`　`packages/core/src/skill/index.ts`
  `SkillCLIOptions`、`runSkillCLI`。

### @midscene/harmony-playground

- `.`　`packages/harmony-playground/src/bin.ts`，验证加载副作用和命令执行。

### @midscene/harmony

- `.`　`packages/harmony/src/index.ts`
  `HarmonyAgent`、`HarmonyAgentOpt`、`HarmonyDevice`、`HarmonyMidsceneTools`、`LaunchNodeInput`、`RunHdcShellNodeInput`、`TerminateNodeInput`、`agentFromHdcDevice`、`getConnectedDevices`、`harmonyAgentTestRunnerNodeDefinitions`、`harmonyPlaygroundPlatform`、`launchInputSchema`、`overrideAIConfig`、`runHdcShellInputSchema`、
  `terminateInputSchema`。
- `./test`　`packages/harmony/src/test-runner-nodes.ts`
  `LaunchNodeInput`、`RunHdcShellNodeInput`、`TerminateNodeInput`、`harmonyAgentTestRunnerNodeDefinitions`、`launchInputSchema`、`runHdcShellInputSchema`、`terminateInputSchema`。
- `./bin`　`packages/harmony/src/bin.ts`，验证加载副作用和命令执行。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/ios-playground

- `.`　`packages/ios-playground/src/bin.ts`，验证加载副作用和命令执行。

### @midscene/ios

- `.`　`packages/ios/src/index.ts`
  `IOSAgent`、`IOSAgentOpt`、`IOSDevice`、`IOSMidsceneTools`、`IOSWebDriverClient`、`LaunchNodeInput`、`RunWdaRequestNodeInput`、`TerminateNodeInput`、`WDAHttpMethod`、`agentFromWebDriverAgent`、`checkIOSEnvironment`、`iosAgentTestRunnerNodeDefinitions`、`iosPlaygroundPlatform`、`launchInputSchema`、
  `overrideAIConfig`、`runWdaRequestInputSchema`、`terminateInputSchema`、`wdaRequestInputSchema`。
- `./test`　`packages/ios/src/test-runner-nodes.ts`
  `LaunchNodeInput`、`RunWdaRequestNodeInput`、`TerminateNodeInput`、`WDAHttpMethod`、`iosAgentTestRunnerNodeDefinitions`、`launchInputSchema`、`runWdaRequestInputSchema`、`terminateInputSchema`、`wdaRequestInputSchema`。
- `./src/bin`　`packages/ios/src/bin.ts`，验证加载副作用和命令执行。
- `./package.json`　发行元数据，核对包名、版本、许可与资源。

### @midscene/playground-app

- `.`　`packages/playground-app/src/index.ts`
  `DeviceInteractionLayer`、`DeviceInteractionLayerProps`、`DeviceSize`、`DeviceType`、`ManualDragActionType`、`PlaygroundApp`、`PlaygroundAppProps`、`PlaygroundControllerActions`、`PlaygroundControllerResult`、`PlaygroundControllerState`、`PlaygroundConversationPanel`、`PlaygroundConversationPanelProps`、`PlaygroundPreview`、`PlaygroundPreviewProps`、
  `PlaygroundThemeProvider`、`usePlaygroundController`。

### @midscene/playground

- `.`　`packages/playground/src/index.ts`
  `AgentFactory`、`BasePlaygroundAdapter`、`BeforeActionHook`、`DescribeRecorderUIEventInput`、`DescribeRecorderUIEventOptions`、`DescribeRecorderUIEventResult`、`ExecutionOptions`、`ExecutionType`、`FormValue`、`LaunchPlaygroundOptions`、`LaunchPlaygroundResult`、`LocalExecutionAdapter`、`PlaygroundAdapter`、`PlaygroundAgent`、
  `PlaygroundConfig`、`PlaygroundCreatedSession`、`PlaygroundExecutionHooks`、`PlaygroundInteractPayload`、`PlaygroundInteractResult`、`PlaygroundPageRecordedEvent`、`PlaygroundPlatformDescriptor`、`PlaygroundPlatformRegistration`、`PlaygroundPlatformSelectorConfig`、`PlaygroundPreviewCapability`、`PlaygroundPreviewDescriptor`、`PlaygroundPreviewKind`、`PlaygroundRecorderCapabilitiesResult`、`PlaygroundRecorderDescribeResult`、
  `PlaygroundRecorderEvent`、`PlaygroundRecorderEventsResult`、`PlaygroundRecorderSourceKind`、`PlaygroundRecorderStartResult`、`PlaygroundReportRef`、`PlaygroundRuntimeInfo`、`PlaygroundSDK`、`PlaygroundServer`、`PlaygroundSessionField`、`PlaygroundSessionFieldOption`、`PlaygroundSessionManager`、`PlaygroundSessionSetup`、`PlaygroundSessionState`、`PlaygroundSessionTarget`、
  `PlaygroundSidecar`、`PrepareMultiPlatformPlaygroundOptions`、`PreparedPlaygroundPlatform`、`RegisteredPlaygroundPlatform`、`RemoteExecutionAdapter`、`ServerResponse`、`ValidationResult`、`buildPlaygroundBrowserUrl`、`createMjpegPreviewDescriptor`、`createScrcpyPreviewDescriptor`、`createScreenshotPreviewDescriptor`、`dataExtractionAPIs`、`definePlaygroundPlatform`、`describeRecorderUIEvent`、
  `describeRecorderUIEvents`、`executeAction`、`formatErrorMessage`、`getRecorderUIEventTargetRect`、`launchPreparedPlaygroundPlatform`、`noReplayAPIs`、`playgroundForAgent`、`playgroundForAgentFactory`、`playgroundForPlatforms`、`playgroundForSessionManager`、`prepareMultiPlatformPlayground`、`resolvePreparedLaunchOptions`、`validateStructuredParams`、`validationAPIs`。
- `./recorder-ui-describer`　`packages/playground/src/recorder-ui-describer.ts`
  `DescribeRecorderUIEventInput`、`DescribeRecorderUIEventOptions`、`DescribeRecorderUIEventResult`、`describeRecorderUIEvent`、`describeRecorderUIEvents`、`getRecorderUIEventTargetRect`。

### @midscene/recorder-ui

- `.`　`packages/recorder/src/index.tsx`
  `Button`、`ChromeRecordedEvent`、`EventRecorder`、`RecordTimeline`、`RecordedEvent`、`convertToChromeEvent`、`convertToChromeEvents`。

### @midscene/shared

- `.`　`packages/shared/src/index.ts`
  `default`。
- `./constants`　`packages/shared/src/constants/index.ts`
  `CONTAINER_MINI_HEIGHT`、`CONTAINER_MINI_WIDTH`、`DEFAULT_WAIT_FOR_NAVIGATION_TIMEOUT`、`DEFAULT_WAIT_FOR_NETWORK_IDLE_CONCURRENCY`、`DEFAULT_WAIT_FOR_NETWORK_IDLE_TIMEOUT`、`DEFAULT_WDA_PORT`、`NodeType`、`PLAYGROUND_SERVER_PORT`、`PLAYWRIGHT_EXAMPLE_CODE`、`PREVIEW_TEXT_INPUT_BATCH_DELAY_MS`、`PREVIEW_WHEEL_SCROLL_BATCH_DELAY_MS`、`RECORDER_INPUT_BATCH_DELAY_MS`、`RECORDER_SCROLL_BATCH_DELAY_MS`、`SCRCPY_ADB_CONNECT_TIMEOUT_MS`、
  `SCRCPY_PREVIEW_METADATA_TIMEOUT_MS`、`SCRCPY_PUSH_TIMEOUT_MS`、`SCRCPY_SERVER_PORT`、`SCRCPY_START_TIMEOUT_MS`、`SCRCPY_VIDEO_STREAM_TIMEOUT_MS`、`TEXT_MAX_SIZE`、`TEXT_SIZE_THRESHOLD`、`WEBDRIVER_ELEMENT_ID_KEY`、`YAML_EXAMPLE_CODE`。
- `./extractor`　`packages/shared/src/extractor/index.ts`
  `ElementInfo`、`ElementNode`、`descriptionOfTree`、`getElementInfoByXpath`、`getElementXpath`、`getNodeInfoByXpath`、`getXpathsById`、`getXpathsByPoint`、`isNotContainerElement`、`traverseTree`、`treeToList`、`trimAttributes`、`truncateText`、`webExtractNodeTree`、
  `webExtractNodeTreeAsString`、`webExtractTextWithPosition`。
- `./img`　`packages/shared/src/img/index.ts`
  `ConstrainBase64ImageToMaxSizeOptions`、`JpegBase64DataUrl`、`NormalizeScreenshotBase64Options`、`ResizeBase64ImageToJpegOptions`、`ValidateScreenshotBufferOptions`、`annotateRects`、`compositeElementInfoImg`、`compositePointMarkerImg`、`constrainBase64ImageToMaxSize`、`convertBase64ImageToJpeg`、`convertImgBufferToJpeg`、`createImgBase64ByFormat`、`cropByRect`、`encodedImageInfoOfBuffer`、
  `httpImg2Base64`、`imageInfoOfBase64`、`inferBase64ImageFormat`、`isValidImageBuffer`、`isValidJPEGImageBuffer`、`isValidPNGImageBuffer`、`localImg2Base64`、`normalizeBase64Image`、`normalizeScreenshotBase64`、`padBase64ImageToMinimumSize`、`paddingToMatchBlockByBase64`、`parseBase64`、`preProcessImageUrl`、`processImageElementInfo`、
  `resizeAndConvertImgBuffer`、`resizeBase64ImageToJpeg`、`resizeImgBase64`、`saveBase64Image`、`scaleImage`、`validateScreenshotBuffer`、`zoomForGPT4o`。
- `./node`　`packages/shared/src/node/index.ts`
  `findAvailablePort`、`findNearestPackageJson`、`getElementInfosScriptContent`、`getExtraReturnLogic`、`getRunningPkgInfo`、`isPortAvailable`。
- `./types`　`packages/shared/src/types/index.ts`
  `BaseElement`、`ElementTreeNode`、`LocateResultElement`、`Point`、`Rect`、`Size`、`WebElementInfo`。
- `./env`　`packages/shared/src/env/index.ts`
  `ALL_ENV_KEYS`、`BASIC_ENV_KEYS`、`BOOLEAN_ENV_KEYS`、`CreateOpenAIClientFn`、`DOCKER_CONTAINER`、`GLOBAL_ENV_KEYS`、`GlobalConfigManager`、`IModelConfig`、`IModelConfigForDefault`、`IModelConfigForDefaultLegacy`、`IModelConfigForInsight`、`IModelConfigForLocate`、`IModelConfigForPlanning`、`MATCH_BY_POSITION`、
  `MIDSCENE_ADB_PATH`、`MIDSCENE_ADB_REMOTE_HOST`、`MIDSCENE_ADB_REMOTE_PORT`、`MIDSCENE_ANDROID_IME_STRATEGY`、`MIDSCENE_ANDROID_SCREENSHOT_STRATEGY`、`MIDSCENE_CACHE`、`MIDSCENE_CACHE_MAX_FILENAME_LENGTH`、`MIDSCENE_CHROME_PATH`、`MIDSCENE_DANGEROUSLY_PRINT_ALL_CONFIG`、`MIDSCENE_DEBUG_MODE`、`MIDSCENE_DEBUG_MODEL_PROFILE`、`MIDSCENE_DEBUG_MODEL_RESPONSE`、`MIDSCENE_INSIGHT_MODEL_API_KEY`、`MIDSCENE_INSIGHT_MODEL_AUTH_MODE`、
  `MIDSCENE_INSIGHT_MODEL_BASE_URL`、`MIDSCENE_INSIGHT_MODEL_ENDPOINT`、`MIDSCENE_INSIGHT_MODEL_EXTRA_BODY_JSON`、`MIDSCENE_INSIGHT_MODEL_FAMILY`、`MIDSCENE_INSIGHT_MODEL_HTTP_PROXY`、`MIDSCENE_INSIGHT_MODEL_INIT_CONFIG_JSON`、`MIDSCENE_INSIGHT_MODEL_NAME`、`MIDSCENE_INSIGHT_MODEL_PROTOCOL`、`MIDSCENE_INSIGHT_MODEL_REASONING_BUDGET`、`MIDSCENE_INSIGHT_MODEL_REASONING_EFFORT`、`MIDSCENE_INSIGHT_MODEL_REASONING_ENABLED`、`MIDSCENE_INSIGHT_MODEL_RESPONSE_FORMAT`、`MIDSCENE_INSIGHT_MODEL_RETRY_COUNT`、`MIDSCENE_INSIGHT_MODEL_RETRY_INTERVAL`、
  `MIDSCENE_INSIGHT_MODEL_SOCKS_PROXY`、`MIDSCENE_INSIGHT_MODEL_STREAM_MODE`、`MIDSCENE_INSIGHT_MODEL_TEMPERATURE`、`MIDSCENE_INSIGHT_MODEL_TIMEOUT`、`MIDSCENE_IOS_DEVICE_CLASS_OVERRIDE`、`MIDSCENE_IOS_DEVICE_UDID`、`MIDSCENE_IOS_SIMULATOR_UDID`、`MIDSCENE_LANGFUSE_DEBUG`、`MIDSCENE_LANGSMITH_DEBUG`、`MIDSCENE_LOCATE_MODEL_API_KEY`、`MIDSCENE_LOCATE_MODEL_AUTH_MODE`、`MIDSCENE_LOCATE_MODEL_BASE_URL`、`MIDSCENE_LOCATE_MODEL_ENDPOINT`、`MIDSCENE_LOCATE_MODEL_EXTRA_BODY_JSON`、
  `MIDSCENE_LOCATE_MODEL_FAMILY`、`MIDSCENE_LOCATE_MODEL_HTTP_PROXY`、`MIDSCENE_LOCATE_MODEL_INIT_CONFIG_JSON`、`MIDSCENE_LOCATE_MODEL_NAME`、`MIDSCENE_LOCATE_MODEL_PROTOCOL`、`MIDSCENE_LOCATE_MODEL_REASONING_BUDGET`、`MIDSCENE_LOCATE_MODEL_REASONING_EFFORT`、`MIDSCENE_LOCATE_MODEL_REASONING_ENABLED`、`MIDSCENE_LOCATE_MODEL_RESPONSE_FORMAT`、`MIDSCENE_LOCATE_MODEL_RETRY_COUNT`、`MIDSCENE_LOCATE_MODEL_RETRY_INTERVAL`、`MIDSCENE_LOCATE_MODEL_SOCKS_PROXY`、`MIDSCENE_LOCATE_MODEL_STREAM_MODE`、`MIDSCENE_LOCATE_MODEL_TEMPERATURE`、
  `MIDSCENE_LOCATE_MODEL_TIMEOUT`、`MIDSCENE_MCP_CHROME_PATH`、`MIDSCENE_MODEL_API_KEY`、`MIDSCENE_MODEL_AUTH_MODE`、`MIDSCENE_MODEL_BASE_URL`、`MIDSCENE_MODEL_ENDPOINT`、`MIDSCENE_MODEL_EXTRA_BODY_JSON`、`MIDSCENE_MODEL_FAMILY`、`MIDSCENE_MODEL_HTTP_PROXY`、`MIDSCENE_MODEL_INIT_CONFIG_JSON`、`MIDSCENE_MODEL_NAME`、`MIDSCENE_MODEL_PROTOCOL`、`MIDSCENE_MODEL_REASONING_BUDGET`、`MIDSCENE_MODEL_REASONING_EFFORT`、
  `MIDSCENE_MODEL_REASONING_ENABLED`、`MIDSCENE_MODEL_RESPONSE_FORMAT`、`MIDSCENE_MODEL_RETRY_COUNT`、`MIDSCENE_MODEL_RETRY_INTERVAL`、`MIDSCENE_MODEL_SOCKS_PROXY`、`MIDSCENE_MODEL_STREAM_MODE`、`MIDSCENE_MODEL_TEMPERATURE`、`MIDSCENE_MODEL_TIMEOUT`、`MIDSCENE_OPENAI_HTTP_PROXY`、`MIDSCENE_OPENAI_INIT_CONFIG_JSON`、`MIDSCENE_OPENAI_SOCKS_PROXY`、`MIDSCENE_PLANNING_MODEL_API_KEY`、`MIDSCENE_PLANNING_MODEL_AUTH_MODE`、`MIDSCENE_PLANNING_MODEL_BASE_URL`、
  `MIDSCENE_PLANNING_MODEL_ENDPOINT`、`MIDSCENE_PLANNING_MODEL_EXTRA_BODY_JSON`、`MIDSCENE_PLANNING_MODEL_FAMILY`、`MIDSCENE_PLANNING_MODEL_HTTP_PROXY`、`MIDSCENE_PLANNING_MODEL_INIT_CONFIG_JSON`、`MIDSCENE_PLANNING_MODEL_NAME`、`MIDSCENE_PLANNING_MODEL_PROTOCOL`、`MIDSCENE_PLANNING_MODEL_REASONING_BUDGET`、`MIDSCENE_PLANNING_MODEL_REASONING_EFFORT`、`MIDSCENE_PLANNING_MODEL_REASONING_ENABLED`、`MIDSCENE_PLANNING_MODEL_RESPONSE_FORMAT`、`MIDSCENE_PLANNING_MODEL_RETRY_COUNT`、`MIDSCENE_PLANNING_MODEL_RETRY_INTERVAL`、`MIDSCENE_PLANNING_MODEL_SOCKS_PROXY`、
  `MIDSCENE_PLANNING_MODEL_STREAM_MODE`、`MIDSCENE_PLANNING_MODEL_TEMPERATURE`、`MIDSCENE_PLANNING_MODEL_TIMEOUT`、`MIDSCENE_PREFERRED_LANGUAGE`、`MIDSCENE_RECORD_MODEL_CALL`、`MIDSCENE_REPLANNING_CYCLE_LIMIT`、`MIDSCENE_REPORT_QUIET`、`MIDSCENE_REPORT_TAG_NAME`、`MIDSCENE_RUN_DIR`、`MIDSCENE_USE_DOUBAO_VISION`、`MIDSCENE_USE_GEMINI`、`MIDSCENE_USE_QWEN3_VL`、`MIDSCENE_USE_QWEN_VL`、`MIDSCENE_USE_VLM_UI_TARS`、
  `MIDSCENE_USE_VL_MODEL`、`MODEL_ENV_KEYS`、`MODEL_FAMILY_VALUES`、`ModelConfigManager`、`NUMBER_ENV_KEYS`、`OPENAI_API_KEY`、`OPENAI_BASE_URL`、`STRING_ENV_KEYS`、`TEnvKeys`、`TGlobalConfig`、`TIntent`、`TModelAuthMode`、`TModelConfig`、`TModelFamily`、
  `TModelProtocol`、`TModelReasoningEnabled`、`TModelResponseFormat`、`TModelStreamMode`、`UITarsModelVersion`、`UNUSED_ENV_KEYS`、`getPreferredLanguage`、`globalConfigManager`、`globalModelConfigManager`、`overrideAIConfig`。
- `./polyfills`　`packages/shared/src/polyfills/index.ts`
  `AsyncLocalStorage`。
- `./utils`　`packages/shared/src/utils.ts`
  `antiEscapeScriptTag`、`assert`、`escapeScriptTag`、`generateHashId`、`ifInBrowser`、`ifInNode`、`ifInWorker`、`isPlainObject`、`logMsg`、`mergeAndNormalizeAppNameMapping`、`normalizeForComparison`、`repeat`、`replaceIllegalPathCharsAndSpace`、`sha256Hex`、
  `uuid`。
- `./common`　`packages/shared/src/common.ts`
  `ERROR_CODE_NOT_IMPLEMENTED_AS_DESIGNED`、`defaultRunDirName`、`getMidsceneRunBaseDir`、`getMidsceneRunDir`、`getMidsceneRunSubDir`、`resolveMidsceneRunDir`、`runWithMidsceneRunDir`、`setMidsceneRunDir`。
- `./agent-tools`　`packages/shared/src/agent-tools/index.ts`
  `AGENT_AI_CONTEXT_KEYS`、`AI_API_NAMES`、`ActionSpaceItem`、`AgentAIContextKey`、`AgentAIContexts`、`AgentBehaviorInitArgs`、`AiApiName`、`BaseAgent`、`BaseAgentProgressEvent`、`BaseDevice`、`BaseMidsceneTools`、`BaseUIObservation`、`BaseUIObserver`、`BaseUIObserverOptions`、
  `IMidsceneTools`、`InitArgSpec`、`RecordToReportOptions`、`RecordToReportScreenshot`、`SerializedError`、`TOOL_BEHAVIOR_FLAGS`、`Tool`、`ToolBehaviorFlag`、`ToolCliMetadata`、`ToolCliOption`、`ToolDefaults`、`ToolDefinition`、`ToolHandler`、`ToolResult`、
  `ToolResultContent`、`ToolSchema`、`UIObservationFrame`、`UIObservationRecord`、`UIObservationRecordMetadata`、`UIObservationRecordWriter`、`UserPromptLike`、`agentBehaviorInitArgShape`、`cloneUIObservationRecord`、`composeUserPrompt`、`createNamespacedInitArgSchema`、`defaultAppLoadingCheckIntervalMs`、`defaultAppLoadingTimeoutMs`、`defaultObservationRecordPath`、
  `extractAgentBehaviorInitArgs`、`extractNamespacedArgs`、`generateCommonTools`、`generateToolsFromActionSpace`、`getAgentInitArgsSignature`、`getErrorMessage`、`getErrorStack`、`getSystemChromePath`、`isAgentAIContextKey`、`mergeToolDefaults`、`parseUIObservationRecord`、`readUIObservationRecord`、`resolveChromePath`、`resolveToolDefaults`、
  `sanitizeNamespacedArgs`、`serializeError`、`shouldRebuildAgentForInitArgs`、`stripBehaviorFlags`、`truncateSerializedErrorString`、`writeUIObservationRecord`。
- `./agent-tools/*`　见下列通配符展开规则。
- `./cli`　`packages/shared/src/cli/index.ts`
  `CLIError`、`CLIExtraCommand`、`CLIRunnerOptions`、`attachCliVerboseDumpListener`、`createRecordCliCommand`、`emitCliVerboseEvent`、`getCliVerboseContext`、`isCliVerboseEnabled`、`parseCliArgs`、`parseValue`、`removePrefix`、`reportCLIError`、`runToolsCLI`、`stripVerboseFlag`、
  `withCliVerboseContext`。
- `./recorder`　`packages/shared/src/recorder.ts`
  `DEFAULT_MIDSCENE_RECORDER_MARKDOWN_MAX_SCREENSHOTS`、`MidsceneRecorderElementRect`、`MidsceneRecorderEvent`、`MidsceneRecorderEventType`、`MidsceneRecorderGeneratedCode`、`MidsceneRecorderMarkdownScreenshotAsset`、`MidsceneRecorderMarkdownScreenshotOptions`、`MidsceneRecorderPageInfo`、`MidsceneRecorderPlatformId`、`MidsceneRecorderScreenshotAssetRef`、`MidsceneRecorderSemantic`、`MidsceneRecorderSemanticAction`、`MidsceneRecorderSemanticAiDescribe`、`MidsceneRecorderSemanticConfidence`、
  `MidsceneRecorderSemanticSource`、`MidsceneRecorderSemanticStatus`、`MidsceneRecorderSourceKind`、`MidsceneRecorderTarget`、`buildMidsceneRecorderActionSummary`、`buildMidsceneRecorderReplayInstruction`、`createMidsceneRecorderMarkdownScreenshotAssets`、`getMidsceneRecorderEventDescription`、`getMidsceneRecorderScreenshotsForLLM`、`getMidsceneRecorderSemantic`、`sanitizeMidsceneRecorderFileName`、`stringifyMidsceneRecorderTargetBlock`。
- `./logger`　`packages/shared/src/logger.ts`
  `ConsoleLogEntry`、`ConsoleLogScope`、`ConsoleWarningDetails`、`DebugFunction`、`enableDebug`、`getDebug`、`logReport`、`runWithConsoleLogHandler`、`runWithConsoleLogScope`、`setLogDirectoryResolver`。
- `./*`　见下列通配符展开规则。

### @midscene/test

- `.`　`packages/test/src/index.ts`
  `Awaitable`、`CaseDefinition`、`CaseExecutionContext`、`CaseExecutionError`、`CaseInput`、`CaseNodePhase`、`CaseRunOutcome`、`CaseRunResult`、`CaseRunStatus`、`CaseRunner`、`CaseRunnerOptions`、`CollectWorkflowDocumentOptions`、`CollectedCase`、`CollectedDocumentLifecycle`、
  `CollectedWorkflowDocument`、`CreateDocumentRuntimeOptions`、`DefineNodeOptions`、`DefineNodeWithSchemaOptions`、`DocumentNodePhase`、`DuplicateNodeError`、`DurationInput`、`FatalDeviceError`、`NativeWorkflowFormatError`、`NodeCaseContext`、`NodeDefinition`、`NodeDefinitionError`、`NodeDefinitionWithSchema`、`NodeDocumentContext`、
  `NodeExecutionContext`、`NodeExecutionError`、`NodeExecutionPhase`、`NodeExecutionReturn`、`NodeInputSchema`、`NodeInputValidationError`、`NodeNotFoundError`、`NodeRegistry`、`NodeReportCollector`、`NodeReportTrace`、`NodeResult`、`NodeScopeTeardown`、`NodeScopeTeardownError`、`NodeScopeTeardownResult`、
  `NormalizedCaseDefinition`、`NormalizedStep`、`NormalizedStepMeta`、`ProjectRuntime`、`ProjectRuntimeOptions`、`ProjectRuntimeResult`、`ProjectSetupError`、`ProjectTeardownError`、`ResolveNodeForNormalization`、`ResolveWorkflowVariablesOptions`、`RunCollectedCaseOptions`、`RunWorkflowDocumentOptions`、`StepExecutionInfo`、`StepInput`、
  `StepMetaInput`、`StepResultHandler`、`StepRunResult`、`StepStartHandler`、`StepTimeoutError`、`StepValue`、`TestResultMarkdownOptions`、`VariableResolutionLocation`、`WorkflowDocumentDefinition`、`WorkflowDocumentExecutionError`、`WorkflowDocumentExecutionResult`、`WorkflowDocumentRunResult`、`WorkflowDocumentRuntime`、`WorkflowDocumentSource`、
  `WorkflowError`、`WorkflowErrorOptions`、`WorkflowLifecycleError`、`WorkflowParseError`、`buildTestRunReportDump`、`collectTestRunReportSources`、`collectWorkflowDocument`、`createCaseId`、`createCaseRunner`、`createDocumentRuntime`、`createProjectRuntime`、`createWorkflowDocumentId`、`defineNode`、`isFatalDeviceError`、
  `normalizeNodeExecutionError`、`normalizeStep`、`normalizeSteps`、`renderTestResultMarkdown`、`resolveWorkflowVariables`、`runWorkflowDocument`、`sanitizeReportError`、`sanitizeReportText`、`sanitizeReportValue`、`writeTestResultMarkdown`、`z`。
- `./config`　`packages/test/src/cli/index.ts`
  `DEFAULT_TEST_FILE_SELECTION`、`ExecutionProjectDefinition`、`FileSetupContext`、`FileSetupDefinition`、`JsonPrimitive`、`JsonValue`、`LoadedExecutionProject`、`LoadedTestProject`、`NodePackageOptions`、`ProjectSetupContext`、`ProjectSetupDefinition`、`ProjectTeardown`、`ProjectTeardownContext`、`ResolvedExecutionProject`、
  `ResolvedTestOptions`、`ResolvedTestOutputDefinition`、`TestExecutionProjectRunResult`、`TestFileSelection`、`TestOptions`、`TestOutputDefinition`、`TestProjectCaseRunResult`、`TestProjectCollectionError`、`TestProjectDefinition`、`TestProjectRunOptions`、`TestProjectRunResult`、`TestProjectRunSummary`、`TestTagSelection`、`createTestRunId`、
  `defineFileSetup`、`defineProjectSetup`、`defineTestProject`、`discoverTestConfig`、`discoverTestFiles`、`loadTestProject`、`runTestProject`、`validateTestFileSelection`。
- `./midscene`　`packages/test/src/midscene/index.ts`
  `ActionNodeInput`、`AgentProvider`、`AgentReleaseResult`、`AiActNodeInput`、`AiAssertNodeInput`、`AiDragAndDropNodeInput`、`AiInputNodeInput`、`AiKeyboardPressNodeInput`、`AiLongPressNodeInput`、`AiPinchNodeInput`、`AiQueryNodeInput`、`AiScrollNodeInput`、`AiTapNodeInput`、`AiWaitForNodeInput`、
  `AiWaitForNodeOptions`、`CreateMidsceneNodesOptions`、`InsightNodeInput`、`JavascriptNodeInput`、`MidsceneExecutionRef`、`MidsceneUIAgent`、`ObserveNodeInput`、`RecordToReportNodeInput`、`RunGherkinScenarioNodeInput`、`SetAIContextNodeInput`、`WaitNodeInput`、`actionInputSchema`、`aiActInputSchema`、`aiActOptionsInputSchema`、
  `aiAssertInputSchema`、`aiAssertOptionsInputSchema`、`aiDragAndDropInputSchema`、`aiInputInputSchema`、`aiKeyboardPressInputSchema`、`aiLongPressInputSchema`、`aiPinchInputSchema`、`aiQueryInputSchema`、`aiScrollInputSchema`、`aiTapInputSchema`、`aiWaitForInputSchema`、`aiWaitForOptionsInputSchema`、`createAgentTestRunnerNodes`、`createMidsceneNodes`、
  `insightInputSchema`、`insightOptionsInputSchema`、`javascriptInputSchema`、`locateOptionsInputSchema`、`observeInputSchema`、`promptImageInputSchema`、`recordToReportInputSchema`、`recordToReportOptionsInputSchema`、`reportScreenshotInputSchema`、`runGherkinScenarioInputSchema`、`setAIContextInputSchema`、`structuredUserPromptInputSchema`、`userPromptInputSchema`、`waitInputSchema`。
- `./internal/model-command`　`packages/test/src/cli/model-command.ts`
  `CurlCommandItem`、`DotenvLoadOptions`、`buildModelVerifyCurlCommands`、`loadDotenvConfig`、`runModelCommand`。
- `./internal/yaml-runtime`　`packages/test/src/runtime/index.ts`
  `CreateYamlPlayerOptions`、`DotenvLoadOptions`、`SingleYamlExecutionResult`、`YamlAgentConfig`、`YamlStaticServer`、`createYamlAgent`、`createYamlPlayer`、`launchServer`、`loadDotenvConfig`。

### @midscene/visualizer

- `.`　`packages/visualizer/src/index.tsx`
  `AgentContextProvider`、`AnimationScript`、`BaseContextProvider`、`Blackboard`、`CommonAgentOptionFormValues`、`CommonAgentOptionKey`、`CommonAgentOptions`、`ConfigModal`、`ConfigModalEnvField`、`ConfigModalProps`、`ConfigModalTab`、`ContextPreview`、`ContextProvider`、`DeviceType`、
  `DumpMetaInfo`、`EnvConfig`、`EnvConfigProps`、`EnvConfigReminder`、`EnvConfigReminderProps`、`ExecutionOptions`、`ExecutionUxConfig`、`ExecutionUxHint`、`ExternalRunRequest`、`FormValue`、`IndexedDBStorageProvider`、`InfoListItem`、`LocalStorageProvider`、`Logo`、
  `MemoryStorageProvider`、`NavActions`、`NavActionsProps`、`NoOpContextProvider`、`NoOpStorageProvider`、`NotifyErrorOptions`、`Player`、`PlaygroundBranding`、`PlaygroundExecutionStatus`、`PlaygroundResult`、`PlaygroundResultView`、`PlaygroundSDKLike`、`ProgressCallback`、`PromptInput`、
  `PromptInputChromeConfig`、`ReplayScriptsInfo`、`ReportDownloadHandler`、`ReportDownloadRequest`、`ScreenshotViewer`、`ScreenshotViewerMode`、`ServiceModeControl`、`ShinyText`、`StaticContextProvider`、`StorageProvider`、`StorageType`、`UniversalPlayground`、`UniversalPlaygroundConfig`、`UniversalPlaygroundDefault`、
  `UniversalPlaygroundProps`、`actionNameForType`、`agentOptionsToFormValues`、`allScriptsFromDump`、`colorForName`、`createStorageProvider`、`detectBestStorageType`、`extractDumpMetaInfo`、`filterBase64Value`、`fullTimeStrWithMilliseconds`、`generateAnimationScripts`、`getPlaceholderForType`、`globalThemeConfig`、`highlightColorForType`、
  `iconForStatus`、`notifyError`、`parseAgentOptionFormValues`、`safeOverrideAIConfig`、`staticAgentFromContext`、`timeCostStrElement`、`timeStr`、`useEnvConfig`、`useGlobalPreference`、`useSafeOverrideAIConfig`、`useServerValid`、`useTextTruncation`、`useTheme`。
- `./history-selector`　`packages/visualizer/src/component/history-selector/index.tsx`
  `HistorySelector`。

### @midscene/web

- `.`　`packages/web-integration/src/index.ts`
  `AgentOpt`、`PageAgent`、`PlayWrightAiFixtureType`、`PlaywrightAgent`、`PlaywrightAiFixture`、`PlaywrightBrowserAgent`、`PlaywrightBrowserAgentCreateOpt`、`PlaywrightBrowserAgentOpt`、`PlaywrightPageAgent`、`PuppeteerAgent`、`PuppeteerBrowserAgent`、`PuppeteerBrowserAgentCreateOpt`、`PuppeteerBrowserAgentOpt`、`PuppeteerPageAgent`、
  `StaticPage`、`StaticPageAgent`、`WebCdpMidsceneTools`、`WebMidsceneTools`、`webPlaygroundPlatform`。
- `./bridge-mode`　`packages/web-integration/src/bridge-mode/index.ts`
  `AgentOverChromeBridge`、`killRunningServer`、`overrideAIConfig`。
- `./bridge-mode-browser`　`packages/web-integration/src/bridge-mode/browser.ts`
  `ExtensionBridgePageBrowserSide`。
- `./puppeteer`　`packages/web-integration/src/puppeteer/index.ts`
  `PuppeteerAgent`、`PuppeteerBrowserAgent`、`PuppeteerBrowserAgentCreateOpt`、`PuppeteerBrowserAgentOpt`、`PuppeteerPageAgent`、`PuppeteerPageAgentOpt`、`PuppeteerWebPage`、`WebPageAgentOpt`、`overrideAIConfig`。
- `./puppeteer-agent-launcher`　`packages/web-integration/src/puppeteer/agent-launcher.ts`
  `BuildChromeArgsOptions`、`buildChromeArgs`、`buildDownloadBehavior`、`defaultUA`、`defaultViewportHeight`、`defaultViewportScale`、`defaultViewportWidth`、`defaultWaitForNetworkIdleTimeout`、`launchPuppeteerPage`、`puppeteerAgentForTarget`、`resolveAiActionContext`。
- `./puppeteer/test`　`packages/web-integration/src/puppeteer/test-runner/index.ts`
  `ClearCookiesNodeInput`、`GotoUrlNodeInput`、`GotoUrlNodeResult`、`PuppeteerCookieProfileContext`、`PuppeteerNodeContext`、`PuppeteerTestRunnerAgent`、`PuppeteerTestRunnerOptions`、`SetCookiesNodeInput`、`SetCookiesNodeResult`、`SetViewportSizeNodeInput`、`clearCookiesInputSchema`、`gotoUrlInputSchema`、`puppeteerAgentTestRunnerNodeDefinitions`、`setCookiesInputSchema`、
  `setViewportSizeInputSchema`。
- `./playwright`　`packages/web-integration/src/playwright/index.ts`
  `PlayWrightAiFixtureType`、`PlaywrightAgent`、`PlaywrightAiFixture`、`PlaywrightAiFixtureOptions`、`PlaywrightBrowserAgent`、`PlaywrightBrowserAgentCreateOpt`、`PlaywrightBrowserAgentOpt`、`PlaywrightPageAgent`、`PlaywrightPageAgentOpt`、`PlaywrightTestRunnerOptions`、`PlaywrightWebPage`、`WebPageAgentOpt`、`overrideAIConfig`。
- `./playwright/agent`　`packages/web-integration/src/playwright/agent.ts`
  `PlaywrightAgent`、`PlaywrightBrowserAgent`、`PlaywrightBrowserAgentCreateOpt`、`PlaywrightBrowserAgentOpt`、`PlaywrightPageAgent`、`PlaywrightPageAgentOpt`、`PlaywrightTestRunnerOptions`、`PlaywrightWebPage`、`WebPageAgentOpt`、`overrideAIConfig`。
- `./playwright-report`　`packages/web-integration/src/playwright/reporter/index.ts`
  `default`。
- `./playwright-reporter`　`packages/web-integration/src/playwright/reporter/index.ts`
  `default`。
- `./chrome-extension`　`packages/web-integration/src/chrome-extension/index.ts`
  `ChromeExtensionProxyPage`、`ChromeExtensionProxyPageAgent`、`ERROR_CODE_NOT_IMPLEMENTED_AS_DESIGNED`、`overrideAIConfig`。
- `./static`　`packages/web-integration/src/static/index.ts`
  `StaticPage`、`StaticPageAgent`。
- `./playwright/test`　`packages/web-integration/src/playwright/test-runner/index.ts`
  `ClearCookiesNodeInput`、`GotoUrlNodeInput`、`GotoUrlNodeResult`、`PlaywrightCookieProfileContext`、`PlaywrightNodeContext`、`PlaywrightTestRunnerAgent`、`PlaywrightTestRunnerOptions`、`SetCookiesNodeInput`、`SetCookiesNodeResult`、`SetViewportSizeNodeInput`、`clearCookiesInputSchema`、`gotoUrlInputSchema`、`playwrightAgentTestRunnerNodeDefinitions`、`setCookiesInputSchema`、
  `setViewportSizeInputSchema`。

### @midscene/webdriver

- `.`　`packages/webdriver/src/index.ts`
  `BaseServiceManager`、`DeviceInfo`、`Point`、`Size`、`WDAConfig`、`WDAElement`、`WDAElementInfo`、`WDAManager`、`WDASession`、`WebDriverClient`、`WebDriverOptions`、`WebDriverRequestError`、`WebDriverRequestOptions`、`WebDriverServiceManager`、
  `makeWebDriverRequest`、`normalizeWebDriverBaseUrl`。

### 通配符入口

从 npm 对应 `1.19.0` 发布包的实际文件名核对。`@midscene/shared` 的 `./*` 具有以下 70 个 ES 模块匹配项，CJS 与声明文件的模块名集合相同；`./agent-tools/*` 与其中同目录条目重叠。具体 key 若也有显式 exports 条目，优先使用显式映射。

- `./agent-tools/agent-behavior-init-args`、`./agent-tools/agent-context`、`./agent-tools/base-tools`、`./agent-tools/chrome-path`、`./agent-tools/cli-report-session`、`./agent-tools/error-formatter`、`./agent-tools/index`、`./agent-tools/init-arg-utils`。
- `./agent-tools/observation-artifact`、`./agent-tools/observation-record`、`./agent-tools/tool-defaults`、`./agent-tools/tool-generator`、`./agent-tools/types`、`./agent-tools/user-prompt`、`./baseDB`、`./cli/cli-args`。
- `./cli/cli-error`、`./cli/cli-runner`、`./cli/cli-value`、`./cli/index`、`./cli/interrupt`、`./cli/record-command`、`./cli/screenshot-file`、`./cli/verbose-ai-act`。
- `./cli/verbose-screenshot`、`./cli/verbose`、`./common`、`./console-context.node`、`./console-context.stub`、`./constants/example-code`、`./constants/index`、`./env/basic`。
- `./env/constants`、`./env/global-config-manager`、`./env/helper`、`./env/index`、`./env/init-debug`、`./env/model-config-manager`、`./env/parse-model-config`、`./env/types`。
- `./env/utils`、`./extractor/constants`、`./extractor/debug`、`./extractor/dom-util`、`./extractor/index`、`./extractor/locator`、`./extractor/tree`、`./extractor/util`。
- `./extractor/web-extractor`、`./img/box-select`、`./img/get-photon`、`./img/get-sharp`、`./img/index`、`./img/info`、`./img/photon-loader`、`./img/transform`。
- `./index`、`./key-alias-utils`、`./logger`、`./node/fs`、`./node/index`、`./node/port`、`./polyfills/async-hooks`、`./polyfills/index`。
- `./recorder`、`./report-artifact`、`./types/index`、`./us-keyboard-layout`、`./utils`、`./zod-schema-utils`。

`@midscene/cli` 的 `./*` 直接指向发布文件。下列 23 个文件含命令、运行时代码、模板、声明、source map 与许可。按各自用途验收 CLI、模型基准页面及资源打包。

- `LICENSE`、`README.md`、`bin/midscene`、`dist/benchmark-grounding/brief-template.html`、`dist/benchmark-grounding/index.mjs`、`dist/benchmark-grounding/index.mjs.map`。
- `dist/benchmark-grounding/ui-template.html`、`dist/es/998.mjs`、`dist/es/998.mjs.map`、`dist/es/framework/index.mjs`、`dist/es/index.mjs`、`dist/es/index.mjs.LICENSE.txt`。
- `dist/es/index.mjs.map`、`dist/es/rslib-runtime.mjs`、`dist/es/rslib-runtime.mjs.map`、`dist/lib/framework/index.js`、`dist/lib/framework/index.js.map`、`dist/lib/index.js`。
- `dist/lib/index.js.LICENSE.txt`、`dist/lib/index.js.map`、`dist/types/framework/index.d.ts`、`dist/types/index.d.ts`、`package.json`。

## 历史入口

对照 `v1.2.2` 与 `v1.19.0` 的包清单，迁移文档需要解释旧项目的这些引用。

- Android / iOS 的 `./mcp-server`、Shared 的 `./mcp` 和独立 MCP 包已退出目标版本。覆盖从旧配置迁向平台 CLI 与 Skills 的样例。
- Web 的 `./agent`、`./mcp-server`、`./ui-utils`、`./utils`、`./yaml` 和旧命令 `midscene-playground` 逐项核实替代入口。`midscene-ios-playground` 转到独立的 iOS Playground 包。
- 旧 `packages/evaluation` 的输入与样例逐项对照新基准，保留仍适用的回归场景。
- Python 0.7.0 独有入口另走兼容测试，包括 `ai_click`、`ai_locate_with_scroll_retry` 和上下文管理器。退役 JS 入口与已有 Python 用户的兼容判断分别记录。
