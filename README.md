# 本地代码仓的智能训练数据生成与处理系统

## 项目简介

本项目旨在为企业自有代码库**自动化生成高质量的大模型微调训练数据**。微调后的模型将具备：

1. **代码库问答能力**：能够回答关于该代码库的相关问题（代码搜索、功能理解、实现细节等）
2. **架构设计能力**：能够基于该代码库的已有代码架构设计新的代码项目方案

系统主要解决两个核心场景：

1. **场景1**：基于业务领域规则自动生成问答对，用于训练模型的代码库问答能力
2. **场景2**：基于代码仓结构生成设计方案和解决方案trace，用于训练模型的架构设计能力

## 核心特性

- ✅ **大模型微调格式支持**：支持Alpaca、ChatML、ShareGPT、LLaMA-Factory等主流微调格式
- ✅ 自动化问答对生成（场景1）
- ✅ 自动化设计方案生成（场景2）
- ✅ GitHub代码仓集成（支持企业自有代码库）
- ✅ 多语言代码支持（Python, Java, JavaScript, Go等）
- ✅ 数据质量验证框架
- ✅ 可扩展的规则引擎
- ✅ 完整的trace支持
- ✅ 与主流微调框架集成（LLaMA-Factory、Unsloth等）

## 功能特性

- ✅ 自动化问答对生成（场景1）
- ✅ 自动化设计方案生成（场景2）
- ✅ GitHub代码仓集成
- ✅ 多语言代码支持（Python, Java, JavaScript, Go等）
- ✅ 数据质量验证框架
- ✅ 可扩展的规则引擎
- ✅ 完整的trace支持

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置

复制并编辑配置文件：

```bash
cp config.yaml.example config.yaml
```

编辑 `config.yaml` 设置GitHub token等配置。

### 使用示例

#### 快速运行 
python process_codedata_final.py

#### 场景1：生成问答对训练数据（Alpaca格式）

```bash
# 生成问答对并转换为Alpaca格式
python src/main.py scenario1 \
    --repository github.com/example/repo \
    --output data/output/qa_pairs_alpaca.jsonl \
    --num_samples 100 \
    --format alpaca
```

#### 场景2：生成设计方案训练数据（ChatML格式）

```bash
# 生成设计方案并转换为ChatML格式
python src/main.py scenario2 \
    --repository github.com/example/repo \
    --output data/output/design_proposals_chatml.jsonl \
    --format chatml \
    --architecture microservices
```

#### 一次性生成完整微调数据集

```bash
# 生成包含场景1和场景2的完整训练数据集
python src/main.py generate \
    --repository github.com/example/repo \
    --output data/output/finetune_dataset.jsonl \
    --format alpaca \
    --scenario both \
    --qa_samples 100 \
    --design_samples 50
```

#### 与LLaMA-Factory集成

```bash
# 生成LLaMA-Factory格式数据
python src/main.py format \
    --input data/output/qa_pairs_raw.jsonl \
    --output data/output/llama_factory_dataset.json \
    --format llama_factory

# 直接用于LLaMA-Factory微调
llamafactory-cli train data/output/llama_factory_dataset.json
```

## 项目结构

```
DataPreparation4CodeLLM/
├── README.md                 # 项目说明文档
├── DESIGN.md                 # 详细设计文档
├── requirements.txt          # Python依赖
├── config.yaml              # 配置文件
├── src/                     # 源代码目录
│   ├── main.py             # 主程序入口
│   ├── config.py           # 配置管理
│   ├── core/               # 核心模块
│   ├── scenario1/          # 场景1：问答对生成
│   ├── scenario2/          # 场景2：设计方案生成
│   ├── validation/         # 数据验证框架
│   └── integration/        # 外部接口集成
├── tests/                   # 测试代码
├── data/                    # 数据目录
└── examples/                # 示例文件
```

## 详细文档

请参阅 [DESIGN.md](DESIGN.md) 了解完整的系统设计文档。

## 输出数据格式

系统支持多种大模型微调格式：

### Alpaca格式
```json
{
  "instruction": "基于代码库上下文回答问题...",
  "input": "如何在代码仓中查找用户认证相关的功能？",
  "output": "用户认证功能位于 auth/ 目录下..."
}
```

### ChatML格式
```json
{
  "messages": [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
  ]
}
```

## 开发计划

- [x] 系统架构设计
- [x] 微调数据格式设计
- [ ] 基础设施搭建
- [ ] 场景1实现（问答对生成）
- [ ] 场景2实现（设计方案生成）
- [ ] 微调格式转换器实现
- [ ] 验证框架实现
- [ ] 测试和优化

## 许可证

MIT License

