# 多模态图片增强功能说明

## 功能概述

本系统新增了图片增强功能，能够使用本地部署的多模态大模型（如 olmocr、qwen-vl 等）对 PDF 中提取的图片进行视觉理解，生成详细的图片描述，并将这些描述添加到 Markdown 文档中对应图片的下方，以提升多模态文档 RAG 的检索效果。

### 适用场景

- 产品图：生成产品特征描述
- 流程图：解析流程步骤和逻辑关系
- 架构图：识别系统组件和连接关系
- 表格：提取表格数据为 Markdown 格式
- 公式：识别数学公式并转换为 LaTeX 格式
- 图表：描述图表类型、数据趋势和关键信息

## 前置要求

### 1. 部署 vLLM 多模态模型服务

使用 vLLM 部署本地多模态模型（以 olmocr 为例）：

```bash
# 安装 vLLM
pip install vllm

# 启动 olmocr 服务
vllm serve olmoe/olmocr \
  --port 8000 \
  --max-model-len 4096 \
  --trust-remote-code

# 或者使用 Qwen-VL
vllm serve Qwen/Qwen2-VL-7B-Instruct \
  --port 8000 \
  --max-model-len 4096 \
  --trust-remote-code
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，设置 vLLM 相关配置：

```env
VLLM_BASE_URL=http://localhost:8000/v1/chat/completions
VLLM_MODEL_NAME=olmocr
VLLM_TEMPERATURE=0.2
VLLM_MAX_TOKENS=2048
```

## API 使用方式

### 方式一：上传时直接启用图片增强

在解析 PDF 时，通过 `enhanceImages` 参数启用图片增强：

```bash
# 1. 上传 PDF
curl -X POST "http://localhost:8000/api/v1/pdf/upload" \
  -F "file=@your_document.pdf"

# 响应示例：
# {"fileId": "f_abc123", "name": "your_document.pdf", "pages": 10}

# 2. 解析 PDF 并启用图片增强
curl -X POST "http://localhost:8000/api/v1/pdf/parse" \
  -H "Content-Type: application/json" \
  -d '{
    "fileId": "f_abc123",
    "enhanceImages": true
  }'

# 响应：{"jobId": "j_xyz789"}
```

### 方式二：解析后单独触发图片增强

先正常解析 PDF，后续再触发图片增强：

```bash
# 1. 上传 PDF
curl -X POST "http://localhost:8000/api/v1/pdf/upload" \
  -F "file=@your_document.pdf"

# 2. 常规解析（不增强图片）
curl -X POST "http://localhost:8000/api/v1/pdf/parse" \
  -H "Content-Type: application/json" \
  -d '{"fileId": "f_abc123", "enhanceImages": false}'

# 3. 单独触发图片增强
curl -X POST "http://localhost:8000/api/v1/pdf/enhance-images" \
  -H "Content-Type: application/json" \
  -d '{
    "fileId": "f_abc123",
    "vllmUrl": "http://localhost:8000/v1/chat/completions",
    "model": "olmocr"
  }'
```

## 工作原理

1. **图片提取**：从 PDF 中提取所有图片，保存到 `data/{fileId}/images/` 目录
2. **生成基础 Markdown**：使用 paddleocr 进行文字识别，生成包含图片引用的 Markdown
3. **图片增强**（可选）：
   - 遍历 Markdown 中的所有图片引用
   - 将图片发送给 vLLM 多模态模型进行视觉理解
   - 模型返回图片的 ALT 文本、描述性标题和详细内容
   - 在图片下方添加描述信息
4. **缓存机制**：已解析的图片结果会缓存在 `data/{fileId}/image_cache.json` 中，避免重复解析

## 输出格式

增强后的 Markdown 在每张图片下方添加：

```markdown
![Image](./images/page1_img1.png)
*图片的描述性标题*
<details><summary>解析</summary>

- 图片内容的详细解析
- 关键信息提取
- 表格数据（如果是表格）
- 公式（如果是公式）

</details>
```

## 性能优化

### 缓存机制

系统会自动缓存已解析的图片，避免重复调用模型：

- 缓存文件位置：`data/{fileId}/image_cache.json`
- 缓存策略：基于图片文件路径
- 清除缓存：删除 `image_cache.json` 文件即可

### 批量处理

系统按顺序处理图片，每张图片独立调用模型。如果需要提高效率，可以考虑：

1. 使用更快的模型或增加 GPU 资源
2. 减少 `max_tokens` 参数以加快生成速度
3. 调整 `temperature` 参数以控制输出质量

## 故障排查

### vLLM 服务无法连接

```bash
# 检查 vLLM 是否正在运行
curl http://localhost:8000/v1/models

# 检查环境变量配置
cat .env | grep VLLM
```

### 图片解析失败

1. 检查图片文件是否存在：`data/{fileId}/images/`
2. 查看后端日志中的错误信息
3. 测试 vLLM 服务是否正常响应：

```bash
curl -X POST "http://localhost:8000/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "olmocr",
    "messages": [{"role": "user", "content": [{"type": "text", "text": "Hello"}]}]
  }'
```

### 增强效果不理想

1. 调整 prompt 模板：修改 `services/parse_images.py` 中的 `DEFAULT_PROMPT`
2. 尝试不同的模型：如 Qwen-VL、LLaVA 等
3. 调整温度参数：降低 `VLLM_TEMPERATURE` 可以让输出更稳定

## 相关文件

- `services/parse_images.py`：图片解析服务核心实现
- `services/pdf_service.py`：PDF 处理和图片增强集成
- `app.py`：API 端点定义
- `.env.example`：环境变量配置示例

## 技术栈

- **vLLM**：高性能 LLM 推理引擎
- **olmocr / Qwen-VL**：开源多模态大模型
- **FastAPI**：后端 API 框架
- **PyMuPDF (fitz)**：PDF 处理
- **Pillow**：图片处理

## 后续优化方向

1. 支持异步批量处理图片
2. 添加进度跟踪和状态查询
3. 支持更多多模态模型
4. 优化 prompt 模板以提高解析质量
5. 添加图片分类，针对不同类型的图片使用不同的 prompt

---

如有问题或建议，请联系开发团队。
