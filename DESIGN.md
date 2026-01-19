# 本地代码仓的智能训练数据生成与处理系统设计文档

## 1. 系统概述

### 1.1 项目目标

本系统旨在为企业自有代码库自动化生成高质量的训练数据，用于**本地大模型微调**。微调后的模型应具备以下能力：
- **代码库问答能力**：能够回答关于该代码库的相关问题（代码搜索、功能理解、实现细节等）
- **架构设计能力**：能够基于该代码库的已有代码架构设计新的代码项目方案

### 1.2 核心场景

系统主要解决两个核心场景：
- **场景1**：基于业务领域规则自动生成问答对，用于训练模型的代码库问答能力
- **场景2**：基于代码仓结构生成设计方案和解决方案trace，用于训练模型的架构设计能力

### 1.3 训练数据特点

- **数据来源**：企业自有代码库（同时支持GitHub公开代码仓作为测试）
- **数据格式**：符合主流大模型微调框架标准（Alpaca、ChatML、ShareGPT等）
- **数据质量**：包含完整的代码上下文、业务场景标注、设计决策trace
- **多语言支持**：支持Python、Java、JavaScript、Go、TypeScript等多种编程语言

## 2. 系统架构设计

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                    训练数据生成系统                            │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │  场景1模块    │    │  场景2模块    │    │  验证框架     │  │
│  │ 问答对生成    │    │ 设计方案生成  │    │ 数据质量评估  │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│         │                    │                    │          │
│         └────────────────────┼────────────────────┘          │
│                              │                                │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              核心基础设施层                            │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │   │
│  │  │代码解析器 │  │规则引擎  │  │数据存储  │          │   │
│  │  └──────────┘  └──────────┘  └──────────┘          │   │
│  └──────────────────────────────────────────────────────┘   │
│                              │                                │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              GitHub代码仓接口层                       │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 核心模块设计

#### 模块1：代码仓分析器 (CodeRepositoryAnalyzer)
**文件**: `src/core/repository_analyzer.py`
**功能**:
- 解析GitHub代码仓结构
- 提取代码文件、目录结构、依赖关系
- 识别编程语言和框架
- 提取代码元数据（函数、类、模块等）

#### 模块2：业务规则提取器 (BusinessRuleExtractor)
**文件**: `src/core/rule_extractor.py`
**功能**:
- 从代码注释、文档、命名规范中提取业务规则
- 识别领域特定术语和概念
- 构建业务场景知识图谱
- 支持多语言代码分析

#### 模块3：问答对生成器 (QAGenerator) - 场景1
**文件**: `src/scenario1/qa_generator.py`
**功能**:
- 基于业务规则生成问答对
- 生成多种类型的问答对（代码搜索、功能理解、实现细节等）
- 为每个问答对标注业务场景
- 确保问答对的多样性和有效性

#### 模块4：设计方案生成器 (DesignGenerator) - 场景2
**文件**: `src/scenario2/design_generator.py`
**功能**:
- 分析代码仓结构
- 生成基于代码仓结构的设计方案
- 提供解决方案和实现trace
- 支持架构设计、模块设计、接口设计等

#### 模块5：数据验证框架 (ValidationFramework)
**文件**: `src/validation/validator.py`
**功能**:
- 验证生成数据的质量
- 检查问答对的逻辑正确性
- 验证设计方案的可执行性
- 提供数据质量评分

#### 模块6：数据存储与管理 (DataManager)
**文件**: `src/core/data_manager.py`
**功能**:
- 管理生成的训练数据
- 支持多种数据格式（JSON、JSONL、CSV）
- 数据版本管理和去重
- 元数据管理

#### 模块6.1：微调数据格式转换器 (FineTuneFormatter)
**文件**: `src/core/finetune_formatter.py`
**功能**:
- 将生成的问答对和设计方案转换为大模型微调标准格式
- 支持多种微调格式：Alpaca、ChatML、ShareGPT、LLaMA-Factory等
- 处理代码上下文的嵌入和格式化
- 确保数据格式符合主流微调框架要求

#### 模块7：GitHub接口 (GitHubInterface)
**文件**: `src/integration/github_client.py`
**功能**:
- 连接GitHub API
- 克隆和分析公开代码仓
- 处理GitHub认证和限流

#### 模块8：主程序入口 (Main)
**文件**: `src/main.py`
**功能**:
- 系统入口点
- 命令行参数解析
- 协调各模块执行

#### 模块9：配置文件管理 (Config)
**文件**: `src/config.py`
**功能**:
- 系统配置管理
- 支持YAML/JSON配置文件
- 环境变量管理

## 3. 数据结构设计

### 3.1 场景1：问答对数据结构（原始格式）

```json
{
  "id": "qa_001",
  "question": "如何在代码仓中查找用户认证相关的功能？",
  "answer": "用户认证功能位于 auth/ 目录下，主要包括 UserAuth 类和 TokenManager 类...",
  "code_context": {
    "repository": "example/repo",
    "files": ["auth/user_auth.py", "auth/token_manager.py"],
    "code_snippets": {
      "auth/user_auth.py": "class UserAuth:\n    def authenticate_user(self, username, password):\n        ...",
      "auth/token_manager.py": "class TokenManager:\n    def generate_token(self, user_id):\n        ..."
    },
    "functions": ["authenticate_user", "generate_token"],
    "classes": ["UserAuth", "TokenManager"]
  },
  "metadata": {
    "business_scenario": "用户认证",
    "question_type": "code_search",
    "difficulty": "medium",
    "language": "python",
    "generated_at": "2024-01-01T00:00:00Z"
  },
  "trace": {
    "rule_source": "business_rule_001",
    "generation_method": "rule_based",
    "confidence": 0.85
  }
}
```

### 3.2 场景1：微调格式（Alpaca格式）

```json
{
  "instruction": "基于以下代码库上下文回答问题。\n\n代码库结构：\n- auth/user_auth.py: 包含UserAuth类，提供用户认证功能\n- auth/token_manager.py: 包含TokenManager类，提供token生成功能\n\n相关代码片段：\n```python\n# auth/user_auth.py\nclass UserAuth:\n    def authenticate_user(self, username, password):\n        # 实现用户认证逻辑\n        pass\n```",
  "input": "如何在代码仓中查找用户认证相关的功能？",
  "output": "用户认证功能位于 auth/ 目录下，主要包括以下组件：\n\n1. **UserAuth类** (auth/user_auth.py)\n   - authenticate_user方法：实现用户认证逻辑\n\n2. **TokenManager类** (auth/token_manager.py)\n   - generate_token方法：生成用户token\n\n要查找相关功能，可以搜索 auth/ 目录下的文件，或者直接查找 UserAuth 和 TokenManager 类。"
}
```

### 3.3 场景1：微调格式（ChatML格式）

```json
{
  "messages": [
    {
      "role": "system",
      "content": "你是一个专业的代码库助手，能够基于代码库上下文回答问题。以下是代码库的结构和相关信息：\n\n代码库：example/repo\n- auth/user_auth.py: UserAuth类，用户认证功能\n- auth/token_manager.py: TokenManager类，token管理功能"
    },
    {
      "role": "user",
      "content": "如何在代码仓中查找用户认证相关的功能？"
    },
    {
      "role": "assistant",
      "content": "用户认证功能位于 auth/ 目录下，主要包括以下组件：\n\n1. **UserAuth类** (auth/user_auth.py)\n   - authenticate_user方法：实现用户认证逻辑\n\n2. **TokenManager类** (auth/token_manager.py)\n   - generate_token方法：生成用户token\n\n要查找相关功能，可以搜索 auth/ 目录下的文件，或者直接查找 UserAuth 和 TokenManager 类。"
    }
  ]
}
```

### 3.4 场景2：设计方案数据结构（原始格式）

```json
{
  "id": "design_001",
  "title": "基于代码仓结构的微服务架构设计方案",
  "description": "针对当前代码仓结构，提出微服务拆分方案...",
  "repository_structure": {
    "root": "example/repo",
    "modules": ["auth", "payment", "notification"],
    "dependencies": {...},
    "entry_points": [...],
    "code_structure": {
      "auth/": ["user_auth.py", "token_manager.py"],
      "payment/": ["payment_processor.py", "billing.py"],
      "notification/": ["email_service.py", "sms_service.py"]
    }
  },
  "design_proposal": {
    "architecture": "microservices",
    "services": [
      {
        "name": "auth-service",
        "responsibility": "用户认证和授权",
        "files": ["auth/**"],
        "interfaces": [...]
      }
    ],
    "design_patterns": ["API Gateway", "Service Discovery"],
    "rationale": "基于代码模块的自然边界进行拆分..."
  },
  "solution": {
    "steps": [
      {
        "step": 1,
        "action": "创建独立的auth-service项目",
        "files_affected": ["auth/**"],
        "code_changes": "..."
      }
    ],
    "implementation_trace": [
      {
        "timestamp": "2024-01-01T00:00:00Z",
        "action": "analyze_structure",
        "result": "identified_3_modules"
      }
    ]
  },
  "metadata": {
    "generated_at": "2024-01-01T00:00:00Z",
    "confidence": 0.90,
    "complexity": "high"
  }
}
```

### 3.5 场景2：微调格式（Alpaca格式）

```json
{
  "instruction": "基于以下代码库结构，设计一个新的微服务架构方案。\n\n当前代码库结构：\n- auth/: 用户认证模块（user_auth.py, token_manager.py）\n- payment/: 支付处理模块（payment_processor.py, billing.py）\n- notification/: 通知服务模块（email_service.py, sms_service.py）\n\n代码库特点：\n- 模块边界清晰\n- 各模块功能相对独立\n- 存在跨模块调用",
  "input": "请基于当前代码库结构，设计一个微服务架构方案，并说明设计理由和实施步骤。",
  "output": "## 微服务架构设计方案\n\n### 1. 架构概述\n基于当前代码库的模块结构，建议拆分为以下三个微服务：\n\n**auth-service（认证服务）**\n- 职责：用户认证和授权\n- 包含文件：auth/目录下的所有文件\n- 接口：RESTful API for authentication\n\n**payment-service（支付服务）**\n- 职责：支付处理和账单管理\n- 包含文件：payment/目录下的所有文件\n- 接口：RESTful API for payment\n\n**notification-service（通知服务）**\n- 职责：邮件和短信通知\n- 包含文件：notification/目录下的所有文件\n- 接口：RESTful API for notifications\n\n### 2. 设计理由\n1. **模块边界清晰**：当前代码库的目录结构已经形成了自然的服务边界\n2. **功能独立性**：各模块功能相对独立，适合拆分为独立服务\n3. **可扩展性**：微服务架构便于各服务独立扩展\n\n### 3. 实施步骤\n1. 创建独立的auth-service项目，迁移auth/目录代码\n2. 创建独立的payment-service项目，迁移payment/目录代码\n3. 创建独立的notification-service项目，迁移notification/目录代码\n4. 实现API Gateway统一入口\n5. 配置服务发现和注册机制\n\n### 4. 设计模式\n- API Gateway：统一API入口\n- Service Discovery：服务注册与发现\n- Circuit Breaker：服务容错机制"
}
```

### 3.6 场景2：微调格式（ChatML格式）

```json
{
  "messages": [
    {
      "role": "system",
      "content": "你是一个专业的软件架构师，能够基于代码库结构设计新的架构方案。以下是代码库的结构：\n\n- auth/: 用户认证模块\n- payment/: 支付处理模块\n- notification/: 通知服务模块"
    },
    {
      "role": "user",
      "content": "请基于当前代码库结构，设计一个微服务架构方案，并说明设计理由和实施步骤。"
    },
    {
      "role": "assistant",
      "content": "## 微服务架构设计方案\n\n### 1. 架构概述\n基于当前代码库的模块结构，建议拆分为以下三个微服务：\n\n**auth-service（认证服务）**\n- 职责：用户认证和授权\n- 包含文件：auth/目录下的所有文件\n\n**payment-service（支付服务）**\n- 职责：支付处理和账单管理\n- 包含文件：payment/目录下的所有文件\n\n**notification-service（通知服务）**\n- 职责：邮件和短信通知\n- 包含文件：notification/目录下的所有文件\n\n### 2. 设计理由\n1. 模块边界清晰：当前代码库的目录结构已经形成了自然的服务边界\n2. 功能独立性：各模块功能相对独立，适合拆分为独立服务\n3. 可扩展性：微服务架构便于各服务独立扩展\n\n### 3. 实施步骤\n1. 创建独立的auth-service项目\n2. 创建独立的payment-service项目\n3. 创建独立的notification-service项目\n4. 实现API Gateway统一入口\n5. 配置服务发现和注册机制"
    }
  ]
}
```

## 4. 核心算法设计

### 4.1 问答对生成算法

**输入**: 业务规则集合、代码仓结构
**输出**: 问答对列表

**流程**:
1. 规则解析：提取业务规则中的关键概念和关系
2. 代码映射：将规则映射到具体代码位置
3. 问题生成：基于规则和代码生成多种类型的问题
   - 代码搜索类：如何找到X功能？
   - 功能理解类：X功能是如何实现的？
   - 实现细节类：X类的主要方法有哪些？
4. 答案生成：基于代码上下文生成准确答案
5. 场景标注：根据规则来源标注业务场景
6. 质量验证：检查问答对的逻辑性和准确性

### 4.2 设计方案生成算法

**输入**: 代码仓结构、架构模式库
**输出**: 设计方案和实现trace

**流程**:
1. 结构分析：分析代码仓的模块结构、依赖关系
2. 模式识别：识别当前架构模式和设计模式
3. 设计方案生成：
   - 基于模块边界提出架构方案
   - 识别可优化的设计点
   - 提出重构建议
4. 解决方案生成：为设计方案提供具体实施步骤
5. Trace生成：记录设计决策的推理过程
6. 可执行性验证：确保方案的可行性

## 5. 数据多样性保证策略

### 5.1 问答对多样性
- **问题类型多样性**：代码搜索、功能理解、实现细节、最佳实践等
- **难度多样性**：简单、中等、困难
- **语言多样性**：支持Python、Java、JavaScript、Go等多语言
- **场景多样性**：覆盖不同业务领域和场景

### 5.2 设计方案多样性
- **架构模式多样性**：微服务、单体、分层架构等
- **设计模式多样性**：工厂模式、观察者模式、策略模式等
- **复杂度多样性**：从简单重构到大规模架构调整

## 6. 数据有效性保证策略

### 6.1 问答对有效性
- **准确性验证**：答案必须与代码实际内容一致
- **完整性验证**：答案应包含足够的信息
- **相关性验证**：问题与答案高度相关
- **可执行性验证**：答案中的代码路径确实存在

### 6.2 设计方案有效性
- **可行性验证**：设计方案在技术上可行
- **一致性验证**：方案与代码仓结构一致
- **完整性验证**：方案包含完整的实施步骤
- **Trace完整性**：每个设计决策都有明确的推理过程

## 7. 技术栈选择

- **编程语言**: Python 3.9+
- **代码解析**: tree-sitter, ast (Python内置)
- **LLM集成**: OpenAI API / 本地LLM (可选，用于增强生成质量)
- **GitHub集成**: PyGithub
- **数据存储**: JSON/JSONL文件，可选SQLite
- **配置管理**: PyYAML
- **测试框架**: pytest
- **微调格式支持**: 
  - Alpaca格式（instruction/input/output）
  - ChatML格式（messages数组）
  - ShareGPT格式
  - LLaMA-Factory格式

## 8. 文件结构

```
DataPreparation4CodeLLM/
├── README.md
├── DESIGN.md (本文档)
├── requirements.txt
├── config.yaml
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── repository_analyzer.py
│   │   ├── rule_extractor.py
│   │   ├── data_manager.py
│   │   └── finetune_formatter.py  # 微调格式转换器
│   ├── scenario1/
│   │   ├── __init__.py
│   │   └── qa_generator.py
│   ├── scenario2/
│   │   ├── __init__.py
│   │   └── design_generator.py
│   ├── validation/
│   │   ├── __init__.py
│   │   └── validator.py
│   └── integration/
│       ├── __init__.py
│       └── github_client.py
├── tests/
│   ├── __init__.py
│   ├── test_qa_generator.py
│   ├── test_design_generator.py
│   └── test_validator.py
├── data/
│   ├── output/
│   └── cache/
└── examples/
    └── sample_repositories.yaml
```

## 9. 快速验证框架设计

### 9.1 验证指标
- **问答对质量指标**:
  - 准确性 (Accuracy): 答案与代码的一致性
  - 完整性 (Completeness): 答案信息的完整程度
  - 相关性 (Relevance): 问题与答案的相关度
  - 多样性 (Diversity): 问题类型的分布

- **设计方案质量指标**:
  - 可行性 (Feasibility): 方案的可执行性
  - 一致性 (Consistency): 与代码仓的一致性
  - 完整性 (Completeness): 方案的完整程度
  - Trace质量 (Trace Quality): 推理过程的清晰度

### 9.2 验证方法
- **自动化验证**: 代码路径存在性检查、语法检查
- **规则验证**: 基于预定义规则的质量检查
- **采样验证**: 人工抽样检查
- **统计验证**: 数据分布统计和异常检测

## 10. 扩展性设计

### 10.1 多语言支持
- 使用tree-sitter支持多语言代码解析
- 语言特定的规则提取器
- 多语言问答对生成模板

### 10.2 可扩展的规则引擎
- 插件化的规则提取器
- 可配置的生成模板
- 支持自定义业务场景

### 10.3 可扩展的数据格式
- 支持多种输出格式（JSON、JSONL、CSV）
- 支持多种微调格式（Alpaca、ChatML、ShareGPT、LLaMA-Factory等）
- 可插拔的数据转换器
- 支持自定义元数据字段
- 支持与主流微调框架集成（LLaMA-Factory、Unsloth、Axolotl等）

### 10.4 微调框架集成
- **LLaMA-Factory**: 支持直接输出LLaMA-Factory格式
- **Unsloth**: 支持Unsloth格式转换
- **Axolotl**: 支持Axolotl格式转换
- **自定义格式**: 支持用户自定义微调格式模板

## 11. 实施计划

### 阶段1：基础设施搭建
1. 项目结构初始化
2. GitHub接口实现
3. 代码仓分析器基础功能

### 阶段2：场景1实现
1. 业务规则提取器
2. 问答对生成器
3. 基础验证框架

### 阶段3：场景2实现
1. 设计方案生成器
2. Trace生成功能
3. 方案验证

### 阶段4：优化与测试
1. 数据质量优化
2. 性能优化
3. 完整测试套件

## 12. 使用示例

### 场景1使用示例：生成问答对训练数据
```bash
# 生成原始格式的问答对
python src/main.py scenario1 \
    --repository github.com/example/repo \
    --output data/output/qa_pairs_raw.jsonl \
    --num_samples 100

# 转换为Alpaca格式用于微调
python src/main.py format \
    --input data/output/qa_pairs_raw.jsonl \
    --output data/output/qa_pairs_alpaca.jsonl \
    --format alpaca

# 转换为ChatML格式用于微调
python src/main.py format \
    --input data/output/qa_pairs_raw.jsonl \
    --output data/output/qa_pairs_chatml.jsonl \
    --format chatml
```

### 场景2使用示例：生成设计方案训练数据
```bash
# 生成原始格式的设计方案
python src/main.py scenario2 \
    --repository github.com/example/repo \
    --output data/output/design_proposals_raw.json \
    --architecture microservices

# 转换为Alpaca格式用于微调
python src/main.py format \
    --input data/output/design_proposals_raw.json \
    --output data/output/design_proposals_alpaca.jsonl \
    --format alpaca \
    --scenario design
```

### 合并场景1和场景2的训练数据
```bash
# 合并两个场景的数据用于完整微调
python src/main.py merge \
    --input data/output/qa_pairs_alpaca.jsonl data/output/design_proposals_alpaca.jsonl \
    --output data/output/finetune_dataset.jsonl \
    --shuffle
```

### 直接生成微调格式数据
```bash
# 一次性生成Alpaca格式的训练数据
python src/main.py generate \
    --repository github.com/example/repo \
    --output data/output/finetune_dataset.jsonl \
    --format alpaca \
    --scenario both \
    --qa_samples 100 \
    --design_samples 50
```

## 13. 微调数据质量保证

### 13.1 数据质量指标
- **代码上下文完整性**: 确保问答对包含足够的代码上下文信息
- **答案准确性**: 答案必须与代码库实际内容一致
- **设计合理性**: 设计方案必须基于代码库实际结构
- **格式规范性**: 输出格式必须符合微调框架要求

### 13.2 数据验证流程
1. **代码路径验证**: 验证答案中提到的代码路径确实存在
2. **代码片段验证**: 验证引用的代码片段与代码库一致
3. **设计一致性验证**: 验证设计方案与代码库结构一致
4. **格式验证**: 验证输出格式符合微调框架要求

### 13.3 数据增强策略
- **代码上下文增强**: 自动提取相关代码片段作为上下文
- **多角度问题生成**: 从不同角度生成问题（搜索、理解、实现）
- **多层级设计方案**: 生成不同复杂度的设计方案
- **Trace信息保留**: 保留设计决策的推理过程

## 14. 与微调框架集成

### 14.1 LLaMA-Factory集成
```bash
# 生成LLaMA-Factory格式数据
python src/main.py format \
    --input data/output/qa_pairs_raw.jsonl \
    --output data/output/llama_factory_dataset.json \
    --format llama_factory

# 直接用于LLaMA-Factory微调
llamafactory-cli train data/output/llama_factory_dataset.json
```

### 14.2 Unsloth集成
```bash
# 生成Unsloth格式数据
python src/main.py format \
    --input data/output/qa_pairs_raw.jsonl \
    --output data/output/unsloth_dataset.jsonl \
    --format unsloth
```

### 14.3 数据格式说明
- **Alpaca格式**: 适用于大多数微调框架，包含instruction/input/output字段
- **ChatML格式**: 适用于对话模型微调，包含messages数组
- **LLaMA-Factory格式**: 专门为LLaMA-Factory优化的格式
- **自定义格式**: 支持用户定义格式模板

## 15. 总结

本设计文档提供了一个完整的系统框架，用于自动化生成基于本地代码仓的大模型微调训练数据。系统设计注重：

- **目标明确**: 专门为大模型微调设计，确保输出格式符合微调框架要求
- **完整性**: 覆盖代码库问答和架构设计两个核心场景
- **可扩展性**: 支持多种微调格式和框架集成
- **质量保证**: 多层次的数据验证机制，确保训练数据质量
- **实用性**: 可直接应用于企业自有代码库和GitHub公开代码仓

系统通过模块化设计，确保各组件职责清晰，便于维护和扩展。同时，通过多样性和有效性保证策略，确保生成的数据质量满足大模型微调需求。微调后的模型将具备：
1. **代码库问答能力**: 能够准确回答关于代码库的问题
2. **架构设计能力**: 能够基于代码库结构设计新的项目方案

