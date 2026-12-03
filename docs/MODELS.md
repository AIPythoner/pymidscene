# 模型配置指南 - Model Configuration

PyMidscene 支持多种视觉大模型，本文档介绍各模型的配置方法。

## 支持的模型

| 模型 | 提供商 | 模型家族 | 推荐场景 |
|------|--------|----------|----------|
| doubao-seed-1.6 | 字节跳动/火山引擎 | doubao-vision | 国内用户首选 |
| qwen-vl-max | 阿里云 | qwen2.5-vl | 国内备选 |
| gpt-4-vision | OpenAI | openai | 海外用户 |
| claude-3 | Anthropic | claude | 海外用户 |

## 配置方式

### 方式一：环境变量（推荐）

创建 `.env` 文件：

```bash
# 豆包模型
MIDSCENE_MODEL_NAME=your-endpoint-id
MIDSCENE_MODEL_API_KEY=your-api-key
MIDSCENE_MODEL_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
MIDSCENE_MODEL_FAMILY=doubao-vision
```

代码中加载：

```python
from dotenv import load_dotenv
load_dotenv()

agent = PlaywrightAgent(page)
```

### 方式二：代码配置

```python
import os

os.environ["MIDSCENE_MODEL_NAME"] = "your-endpoint-id"
os.environ["MIDSCENE_MODEL_API_KEY"] = "your-api-key"
os.environ["MIDSCENE_MODEL_BASE_URL"] = "https://..."
os.environ["MIDSCENE_MODEL_FAMILY"] = "doubao-vision"

agent = PlaywrightAgent(page)
```

### 方式三：model_config 参数

```python
config = {
    "MIDSCENE_MODEL_NAME": "your-endpoint-id",
    "MIDSCENE_MODEL_API_KEY": "your-api-key",
    "MIDSCENE_MODEL_BASE_URL": "https://...",
    "MIDSCENE_MODEL_FAMILY": "doubao-vision",
}

agent = PlaywrightAgent(page, model_config=config)
```

## 从 0.7.0 迁移定位配置

| 用途 | 环境变量前缀 | 使用入口 |
| --- | --- | --- |
| 默认 | `MIDSCENE_MODEL_` | 必填的基础配置，也是各用途缺少专用模型时的回退 |
| 定位 | `MIDSCENE_LOCATE_MODEL_` | `ai_locate`、点击前的定位、两段式定位的两次请求 |
| 查询 | `MIDSCENE_INSIGHT_MODEL_` | `ai_query`、断言与数据提取 |
| 规划 | `MIDSCENE_PLANNING_MODEL_` | `ai_act` 的规划请求 |

0.7.0 中为定位单独配置了 Insight 的项目，请把该模型的名称、地址、密钥和家族复制到 Locate 配置。需要继续用同一模型做查询时保留 Insight 配置。仅配置默认模型的项目可继续使用原配置。

```dotenv
MIDSCENE_LOCATE_MODEL_NAME=qwen-vl-max
MIDSCENE_LOCATE_MODEL_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
MIDSCENE_LOCATE_MODEL_API_KEY=your-key
MIDSCENE_LOCATE_MODEL_FAMILY=qwen2.5-vl
MIDSCENE_LOCATE_MODEL_TIMEOUT=30000
```

各用途以 `NAME` 启用独立配置，`TIMEOUT` 单位为毫秒。`Agent(..., model_config={...})` 接受相同的环境变量名。单步操作可用 `deep_locate=True` 开启两段式定位，显式设置优先于旧参数 `deep_think`。定位失败仍返回 `None`。Auto-GLM 点响应和 Qwen2.5、Doubao 的两坐标数组保留点击中心，并提供 8×8 像素的近似矩形。

本次对照了 Qwen2.5-VL、Qwen3-VL、Qwen3、Qwen3.5、Qwen3.6 和 Qwen4 的定位返回值。前五者接受 `bbox_2d`，Qwen4 接受 `point` 或 `point_2d`。Qwen2.5 使用截图像素，后续家族按 0–1000 归一化。框坐标包含两个端点；点击中心单独计算。实际回包和期望像素记录在 [Qwen 定位样本](../tests/upstream/qwen-locate.json)。

## 各模型详细配置

### 豆包 Doubao（火山引擎）

1. 访问 [火山引擎控制台](https://console.volcengine.com/ark)
2. 创建推理接入点，获取 Endpoint ID
3. 获取 API Key

```bash
MIDSCENE_MODEL_NAME=ep-20250122xxxxxx  # 你的 Endpoint ID
MIDSCENE_MODEL_API_KEY=your-api-key
MIDSCENE_MODEL_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
MIDSCENE_MODEL_FAMILY=doubao-vision
```

### 千问 Qwen（阿里云）

1. 访问 [阿里云 DashScope](https://dashscope.console.aliyun.com/)
2. 开通模型服务，获取 API Key

```bash
MIDSCENE_MODEL_NAME=qwen-vl-max
MIDSCENE_MODEL_API_KEY=sk-xxxxxx
MIDSCENE_MODEL_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
MIDSCENE_MODEL_FAMILY=qwen2.5-vl
```

### OpenAI GPT-4V

```bash
MIDSCENE_MODEL_NAME=gpt-4-vision-preview
MIDSCENE_MODEL_API_KEY=sk-xxxxxx
MIDSCENE_MODEL_BASE_URL=https://api.openai.com/v1
MIDSCENE_MODEL_FAMILY=openai
```

## 坐标系统差异

不同模型返回的坐标格式不同，PyMidscene 会自动处理：

| 模型家族 | 坐标格式 | 说明 |
|----------|----------|------|
| doubao-vision | 归一化 0-1000 | 需要 `x * width / 1000` |
| qwen2.5-vl | 像素坐标 | 直接使用 |
| openai | 像素坐标 | 直接使用 |
| gemini | [y1, x1, y2, x2] | 需要交换顺序 |

## 常见问题

### Q: 为什么点击位置不准确？

A: 检查 `MIDSCENE_MODEL_FAMILY` 是否正确设置。不同模型返回的坐标格式不同，需要正确的模型家族才能正确转换坐标。

### Q: 如何切换模型？

A: 修改环境变量或 `.env` 文件即可，无需修改代码。
## 协议与流式响应

在对应用途的环境变量前缀下设置 `MODEL_PROTOCOL=openai-chat` 或 `openai-responses`。例如 `MIDSCENE_LOCATE_MODEL_PROTOCOL=openai-responses` 只覆盖定位槽位。默认使用各 Python 模型调用路径。OpenAI 兼容协议支持 `MODEL_STREAM_MODE=stream`、`MODEL_EXTRA_BODY_JSON`、`MODEL_INIT_CONFIG_JSON` 中的自定义请求头，以及部分家族的推理配置。运行 `pymidscene model check` 可查看当前槽位、端点和协议，`pymidscene model verify` 可向端点发出合成样本请求。

Jev 定位和布尔任务使用 System One。指定 `MIDSCENE_MODEL_FAMILY=jev` 和 `MIDSCENE_MODEL_ENDPOINT` 可直连 System One 端点，或由 `MIDSCENE_MODEL_BASE_URL` 加上 `/systemone`。支持套用同样的定位、Insight 专用前缀。
