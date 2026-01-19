# 项目执行指南

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置设置

复制配置文件模板：

```bash
cp config.yaml.example config.yaml
```

编辑 `config.yaml`，设置以下配置（可选）：

- **GitHub Token**: 如果需要访问私有仓库或提高API限流，设置 `github.token`
- **LLM配置**: 如果使用LLM增强生成质量，设置 `llm.api_key`

或者通过环境变量设置：

```bash
# Windows PowerShell
$env:GITHUB_TOKEN="your_github_token"
$env:OPENAI_API_KEY="your_openai_api_key"

# Linux/Mac
export GITHUB_TOKEN="your_github_token"
export OPENAI_API_KEY="your_openai_api_key"
```

### 3. 执行命令

#### 场景1：生成问答对训练数据

**生成原始格式的问答对：**

```bash
python src/main.py scenario1 \
    --repository owner/repo \
    --output qa_pairs_raw.jsonl \
    --num-samples 100 \
    --format raw
```

**直接生成Alpaca格式（用于微调）：**

```bash
python src/main.py scenario1 \
    --repository owner/repo \
    --output qa_pairs_alpaca.jsonl \
    --num-samples 100 \
    --format alpaca
```

**生成ChatML格式：**

```bash
python src/main.py scenario1 \
    --repository owner/repo \
    --output qa_pairs_chatml.jsonl \
    --num-samples 100 \
    --format chatml
```

#### 场景2：生成设计方案训练数据

**生成原始格式的设计方案：**

```bash
python src/main.py scenario2 \
    --repository owner/repo \
    --output design_proposals_raw.json \
    --architecture microservices \
    --format raw
```

**生成Alpaca格式（用于微调）：**

```bash
python src/main.py scenario2 \
    --repository owner/repo \
    --output design_proposals_alpaca.jsonl \
    --architecture microservices \
    --format alpaca
```

#### 格式转换

如果已有原始数据，可以转换为其他格式：

```bash
# 转换问答对格式
python src/main.py format \
    --input qa_pairs_raw.jsonl \
    --output qa_pairs_chatml.jsonl \
    --format chatml \
    --scenario qa

# 转换设计方案格式
python src/main.py format \
    --input design_proposals_raw.json \
    --output design_proposals_alpaca.jsonl \
    --format alpaca \
    --scenario design
```

#### 合并数据集

合并多个数据集文件：

```bash
python src/main.py merge \
    --input qa_pairs_alpaca.jsonl design_proposals_alpaca.jsonl \
    --output finetune_dataset.jsonl \
    --shuffle
```

## 使用示例

### 示例1：使用GitHub公开仓库生成问答对

```bash
python src/main.py scenario1 \
    --repository facebook/react \
    --output react_qa_alpaca.jsonl \
    --num-samples 50 \
    --format alpaca
```

### 示例2：生成微服务架构设计方案

```bash
python src/main.py scenario2 \
    --repository microsoft/vscode \
    --output vscode_design_alpaca.jsonl \
    --architecture microservices \
    --format alpaca
```

### 示例3：完整流程 - 生成完整微调数据集

```bash
# 步骤1：生成问答对
python src/main.py scenario1 \
    --repository owner/repo \
    --output qa_pairs.jsonl \
    --num-samples 100 \
    --format alpaca

# 步骤2：生成设计方案
python src/main.py scenario2 \
    --repository owner/repo \
    --output design_proposals.jsonl \
    --format alpaca

# 步骤3：合并数据集
python src/main.py merge \
    --input qa_pairs.jsonl design_proposals.jsonl \
    --output finetune_dataset.jsonl \
    --shuffle
```

## 输出文件说明

### 问答对格式（Alpaca）

```json
{
  "instruction": "基于以下代码库上下文回答问题...",
  "input": "如何在代码仓中查找用户认证相关的功能？",
  "output": "用户认证功能位于 auth/ 目录下..."
}
```

### 设计方案格式（Alpaca）

```json
{
  "instruction": "基于以下代码库结构，设计一个新的架构方案...",
  "input": "请基于当前代码库结构，设计一个架构方案...",
  "output": "## 微服务架构设计方案\n\n### 1. 架构概述..."
}
```

## 与微调框架集成

### LLaMA-Factory

生成的数据可以直接用于LLaMA-Factory：

```bash
# 生成LLaMA-Factory格式数据
python src/main.py scenario1 \
    --repository owner/repo \
    --output llama_factory_dataset.jsonl \
    --format llama_factory

# 使用LLaMA-Factory微调
llamafactory-cli train llama_factory_dataset.jsonl
```

### 其他框架

生成的数据格式兼容以下框架：
- **Alpaca格式**: 适用于大多数微调框架
- **ChatML格式**: 适用于对话模型微调
- **ShareGPT格式**: 适用于ShareGPT格式的框架

## 常见问题

### 1. GitHub API限流

如果遇到API限流问题：
- 设置GitHub Token（在config.yaml或环境变量中）
- 减少并发请求数量

### 2. 代码仓克隆失败

- 检查网络连接
- 确认仓库路径正确（格式：owner/repo）
- 对于私有仓库，确保设置了GitHub Token

### 3. 内存不足

- 减少生成数量（--num-samples）
- 增加代码分析的最大文件大小限制（config.yaml中的max_file_size）

### 4. 数据质量

- 使用验证框架自动过滤低质量数据
- 调整质量阈值（在validator.py中）

## 输出目录结构

```
data/
├── output/          # 生成的训练数据
│   ├── qa_pairs_alpaca.jsonl
│   ├── design_proposals_alpaca.jsonl
│   └── finetune_dataset.jsonl
└── cache/           # 缓存文件
```

## 下一步

生成训练数据后，您可以：

1. **检查数据质量**: 查看生成的数据文件
2. **使用微调框架**: 将数据导入LLaMA-Factory、Unsloth等框架
3. **微调模型**: 使用生成的数据微调大模型
4. **评估效果**: 测试微调后的模型在代码库问答和架构设计任务上的表现

## 技术支持

如有问题，请查看：
- 设计文档: `DESIGN.md`
- 项目README: `README.md`

