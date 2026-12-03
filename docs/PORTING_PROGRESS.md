# PyMidscene 移植进度

本文档记录从 [Midscene.js](https://github.com/web-infra-dev/midscene) 移植到 Python 的进度，方便后续继续使用 AI 辅助翻译。

---

## v1.19.0 续移植（2026-12-03）

上游仍固定在 `da6f80b281e3cf510fa58946c0beed3026aa0ef6`。Python 的新入口和运行命令见 [CLI 文档](CLI.md)，本次对应测试集中在 [续移植回归](../tests/upstream/test_remaining_migration.py)。

| 批次 | 已实现及已验证 | 仍待关闭 |
| --- | --- | --- |
| 2 · 模型 | 增加 Chat Completions 与 Responses 流式解析、槽位级协议和请求体配置。固定 HTTP 回包核对两种协议中的图片字段、定位及用量。接入 Jev System One 的点位和布尔工作流，使用本地 HTTP 对照验证 Endpoint、图片资产和结果。补充多种家族的定位字段和坐标规则。 | 全部家族逐项对照、Jev 规划和任务能力回退、SIWC、线上模型准确率及计费 |
| 3–5 · SDK 与 Test | 新增当前 Agent 上的 `run_yaml`、单场景 Gherkin、带直接图片引用的 Markdown、有界截图观察窗口、动作发现、资源关闭、Test 工程模板和节点发现。官方原生 YAML 对照用例可由 pytest 插件收集和执行。 | 观察的原生流和产物协议、完整规划与取消、全部 Test 项目和节点 schema、步骤级截图关联、JS 宿主原生 fixture 与 reporter |
| 6 · Connect | Python 客户端和服务端增加 MJPEG 预览，提供 OpenAPI 3.1 和可选的 Swagger UI。回环 HTTP 测试覆盖带令牌预览、帧解析、断连清理和 OpenAPI。Agent 和旧 YAML 能调用远程自定义动作。 | 官方扩展协议下的长时间预览、动态动作的完整规划覆盖和设备会话组合 |
| 7 · Grounding Benchmark | 增加 `prepare/run/viewer/report/merge`。官方 200 题通过元数据、图像哈希和边界校验。用其中一题和固定 HTTP 回包实跑 `run`，核对点击命中、解析失败归类、耗时、用量和可选成本，并生成合并报告。 | 同一线上模型的两端对照、官方产物格式的完整互读、默认数据集下载 |
| 8 · 新平台 | 桌面及 Harmony 接入 Python SDK、平台 CLI、旧 YAML 和 Test 资源工厂。Windows 临时窗口实测显示器尺寸、截图像素、点击命中、逐字输入和中文粘贴。模拟 HDC 覆盖截图、输入和系统动作，模拟 RDP 助手进程覆盖协议和退出。 | Windows 多 DPI 多屏、macOS 权限和 Retina、Linux X11/Xvfb、真实 RDP 会话、Harmony 及 Android/iOS 分屏真机 |
| 9 · 工具链 | 发布版 Playground 静态资源可连接 Python 进程，Chromium 对照覆盖建会话、预览、交互、录制导出与回放。Chrome Bridge 在隔离 Chromium 中用 v1.19.0 官方扩展验证两次授权、断线重连、选标签、截图、点击和脚本读取。Puppeteer 启动的 Chrome 与 Python CDP 实测共用页面并保留 JS 对浏览器的所有权。合并的 Test 报告可以在离线 Chromium 中打开用例和步骤。 | Studio 桌面项目与事件契约、官方录制表单、截图流与动态动作、Skills 和宿主发布验收 |
| 10 · 发行 | wheel 与 sdist 放在 `dist/upstream-v1.19.0-continuation/`，沿用开发包版本号 `0.7.0`。Windows Python 3.10.17 从 sdist 安装，3.11.15 与 3.12.10 从 wheel 安装。三套独立环境通过报告及扩展包导入的冒烟检查。 | 跨操作系统发包验收、所有未关闭项及正式发版 |

**回归结果。** 启用官方 JS 对照、Chromium 和 v1.19.0 扩展后，整套收集 497 项，476 项通过，21 项跳过。21 项包含 19 项历史 Agent 构造用例、1 项未标注异步执行的脚本，以及单独运行的 Windows 桌面测试。桌面测试已在当前交互会话中通过。

## v1.19.0 对照结果（2026-12-02）

目标为 `da6f80b281e3cf510fa58946c0beed3026aa0ef6`。以下记录对应以 `332e0fc` 为起点的 Python 工作树。验证环境为 Windows、Python 3.12.10、Node 24。复跑命令及官方最小工程见 [对照环境](../tests/upstream/README.md)。完整范围仍按[验收清单](UPSTREAM_SYNC_v1.19.0_INVENTORY.md)逐项关闭。

| 批次 | 已运行的入口与结果 | 待验收范围 |
| --- | --- | --- |
| 0 | 发布版的六个工程生成了 29–37 个节点的独立 Node Spec。已保存 npm 锁文件、配置、节点输入 schema、示例工程，以及模型配置和坐标输出。 | 全部包导出、类型、别名及旧标签退役项的运行时比较 |
| 1 | `test_public_agent_requests_match_upstream_slots` 从环境变量和隔离配置分别验证四个槽位、仅 Insight 覆盖和默认模型回退。HTTP 请求的模型、地址、凭据和毫秒超时均与官方配置样本对应。深度定位的粗定位、精定位和缓存未命中的点击均走 Locate。 | 云服务准确率另行验收 |
| 2 | 六个 Qwen 家族在公开 Agent 入口发出模拟请求，点、框和中心与发布版 codec 样本一致。覆盖 Auto-GLM 点响应、拒识、两段裁剪偏移和 Qwen4 点字段。HTTP 重试使用所选模型的次数与间隔。 | 其余家族、完整协议/推理参数、按能力回退、SIWC 与线上模型 |
| 3 | 已接入上下文覆盖、清除、冻结和按用途汇总的指标。同名定位缓存从官方 JS 写入，Python 的动作失败并重规划后，官方 JS 读回两条记录，只有失败项的 XPath 更新。 | 观察窗口、完整规划策略、事件/取消生命周期及报告中的所有上下文 |
| 4 | Chrome 实测光标中间插入、替换选区、bulk 单次输入事件。模拟 ADB 核对旋转副屏的目标尺寸和输入命令。模拟 WDA 核对显示器设置回读与几何信息，错误会中止连接并清理会话。 | Android、iOS 分屏真机及其余平台动作和会话组合 |
| 5 | 原生 `cases/steps` 的同一文档分别用官方 runner、Python 节点和 Python 调度的 JS 节点执行，两案通过。已接入文件级资源、生命周期、变量、步骤超时、并发文件及用例重试。套件结果可用内置官方 HTML 查看器离线展开到步骤。 | 完整 Test 项目语义、Gherkin、各类宿主 fixture、报告合并及步骤与 Agent 截图关联 |
| 6 | 官方 JS 客户端 → Python 服务端、Python 客户端 → 官方 JS 服务端均跑过回环 HTTP。覆盖协议、令牌、PNG、点击、自定义动作、错误码及关闭。 | 预览流、OpenAPI/Swagger、动作空间和设备会话的完整互操作 |
| 7 | 离线评分读取官方 200 题。用真值框右下角和显式拒识作固定预测，185 个点和 15 个拒识全部命中。边界、错误预测与请求失败另有回归用例。 | 同模型真实预测、逐题耗时/用量/成本及官方基准 CLI 全部入口 |
| 8–9 | 已导出 Computer、Harmony 等平台的官方最小工程作为对照输入。 | 原生新平台、RDP/Xvfb、Studio、Recorder、Playground、扩展与宿主联调 |
| 10 | 当前开发版已具备模型迁移说明、Connect 服务端 extra、离线报告资源、测试 CLI 和复跑说明。 | 完整发布兼容表、跨系统安装矩阵、实机验收与版本发布 |

**安装包验证。** 在 Windows 的独立 Python 3.12 环境中安装由本次 sdist 构建的 wheel，包版本沿用开发树的 `0.7.0`。已验证 `connect info/action/primitive`、200 题离线评分、Test 命令、JS 节点宿主脚本和 Connect schema 资源。禁用网络后，Chrome 能从单案报告显示定位步骤，也能在套件报告中从总览打开指定用例并查看 `counter.check` 的输入输出。单案 dump 现包含查看器导航所需的 `taskId` 和播放所需的 `uiContext.shotSize`。

**回归结果。** 仓库测试及打包报告冒烟共收集 484 项，464 项通过，20 项跳过。19 项属于旧版 Agent 构造接口的历史用例，另有 1 个未标注异步执行的验证脚本。Playwright 指定版本的 Chromium 已安装，本轮 10 项浏览器集成测试全部执行。Windows Python 3.10.17 从 sdist 安装、3.11.15 及 3.12.10 从 wheel 安装，均通过独立环境的报告冒烟。开发包在 `dist/upstream-v1.19.0-dev/`。

## 历史总体进度（v1.19.0 迁移前）

| 模块 | 状态 | 说明 |
|------|------|------|
| Core Agent | ✅ 完成 | 核心自动化逻辑 |
| AI Model 调用 | ✅ 完成 | Doubao, Qwen 支持 |
| 缓存系统 | ✅ 完成 | XPath 缓存，与 JS 兼容 |
| Playwright 集成 | ✅ 完成 | Web 自动化 |
| 报告生成 | ✅ 完成 | HTML 可视化报告 |
| Android | ✅ 完成 | `pymidscene.android` (adbutils + ADBKeyboard) |
| iOS | ✅ 完成 | `pymidscene.ios` (WebDriverAgent HTTP) |
| Selenium | 📝 待开发 | 占位文档已创建 |

---

## 📁 JS 与 Python 文件对应关系

这是最重要的参考，帮助 AI 快速定位需要翻译的文件。

### Core 模块

| JS 文件 (packages/core/src/) | Python 文件 (pymidscene/core/) | 状态 |
|------------------------------|--------------------------------|------|
| `agent/agent.ts` | `agent/agent.py` | ✅ |
| `agent/task-cache.ts` | `agent/task_cache.py` | ✅ |
| `ai-model/service-caller.ts` | `ai_model/service_caller.py` | ✅ |
| `ai-model/prompt/*.ts` | `ai_model/prompts/*.py` | ✅ |
| `types.ts` | `types.py` | ✅ |
| `utils.ts` | `shared/utils.py` | ✅ |

### Web Integration 模块

| JS 文件 (packages/web-integration/src/) | Python 文件 | 状态 |
|-----------------------------------------|-------------|------|
| `playwright/page.ts` | `web_integration/playwright/page.py` | ✅ |
| `playwright/agent.ts` | `web_integration/playwright/agent.py` | ✅ |
| `puppeteer/*.ts` | - | ❌ 未移植 |

### 待移植模块

| JS 模块 | Python 目标位置 | 优先级 |
|---------|-----------------|--------|
| `packages/web-integration/src/puppeteer/` | `web_integration/puppeteer/` | 低 |
| `packages/android/` | `android/` | ✅ **已完成** |
| `packages/ios/` | `ios/` | ✅ **已完成** |
| `packages/visualizer/` | - | 低 (可复用 JS 版) |

---

## 🎯 核心 API 对照

| JS API | Python API | 状态 |
|--------|------------|------|
| `agent.aiLocate(desc)` | `agent.ai_locate(desc)` | ✅ |
| `agent.aiClick(desc)` | `agent.ai_click(desc)` | ✅ |
| `agent.aiInput(desc, text)` | `agent.ai_input(desc, text)` | ✅ |
| `agent.aiQuery(schema)` | `agent.ai_query(schema)` | ✅ |
| `agent.aiAssert(assertion)` | `agent.ai_assert(assertion)` | ✅ |
| `agent.aiAction(prompt)` | `agent.ai_action(prompt)` | ❌ 待移植 |
| `agent.aiWaitFor(condition)` | - | ❌ 待移植 |

---

## 🔧 模型支持状态

| 模型 | JS 版本 | Python 版本 | 说明 |
|------|---------|-------------|------|
| Doubao Vision | ✅ | ✅ | 0-1000 归一化坐标 |
| Qwen VL | ✅ | ✅ | 标准像素坐标 |
| OpenAI GPT-4V | ✅ | ⚠️ 部分 | 需要测试 |
| Claude | ✅ | ⚠️ 部分 | 需要测试 |
| Gemini | ✅ | ⚠️ 部分 | 坐标格式 [y1,x1,y2,x2] |

---

## 📝 移植注意事项

### 1. 坐标系统差异

不同模型返回不同格式的坐标，转换逻辑在 `shared/utils.py`:

```python
def adapt_bbox(bbox, width, height, model_family):
    if model_family == "doubao-vision":
        # 归一化 0-1000 -> 像素
        return adapt_doubao_bbox(bbox, width, height)
    elif model_family == "gemini":
        # [y1,x1,y2,x2] -> [x1,y1,x2,y2]
        return adapt_gemini_bbox(bbox, width, height)
    else:
        return bbox
```

### 2. 缓存格式

Python 版本已与 JS 版本缓存格式对齐：

```yaml
midsceneVersion: 1.0.0
cacheId: my_task
caches:
  - type: locate
    prompt: 登录按钮
    cache:
      xpaths:
        - /html/body/div[1]/button[1]
```

### 3. 异步 API

Python 使用 `async/await`，与 JS 类似：

```python
# Python
async def main():
    await agent.ai_click("按钮")

# JS
async function main() {
    await agent.aiClick("按钮");
}
```

---

## 🚀 后续移植建议

### 优先级 1：完善现有功能
- [ ] 添加 `ai_action()` 方法（复杂多步操作）
- [ ] 添加 `ai_wait_for()` 方法（等待条件）
- [ ] 完善 OpenAI/Claude 模型支持

### 优先级 2：新平台支持
- [ ] Selenium WebDriver 集成
- [ ] Android (Appium) 支持
- [ ] iOS 支持

### 优先级 3：工具链
- [ ] CLI 命令行工具
- [ ] YAML 工作流支持
- [ ] pytest 插件

---

## 📞 参考资源

- **JS 源码**: https://github.com/web-infra-dev/midscene
- **官方文档**: https://midscenejs.com
- **Python 仓库**: https://github.com/AIPythoner/pymidscene

---

**最后更新**: 2025-02-05
