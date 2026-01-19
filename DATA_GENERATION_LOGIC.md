# 数据生成逻辑说明文档

## 目录

1. [概述](#概述)
2. [场景1：问答对生成流程](#场景1问答对生成流程)
3. [场景2：设计方案生成流程](#场景2设计方案生成流程)
4. [数据格式转换](#数据格式转换)
5. [质量保证机制](#质量保证机制)
6. [数据生成示例](#数据生成示例)

---

## 概述

本系统采用**基于规则的数据生成方法**，通过分析代码仓结构、提取业务规则，自动生成高质量的训练数据。整个过程完全自动化，无需人工标注，可直接用于大模型微调。

### 核心特点

- **基于规则生成**：不依赖LLM（可选增强），基于代码结构分析，结果可复现
- **代码上下文嵌入**：每个数据样本都包含相关代码片段和代码仓结构信息
- **多样性保证**：多种问题类型和架构模式，从不同角度生成数据
- **质量保证**：自动验证数据完整性，质量评分过滤，代码路径存在性检查

---

## 场景1：问答对生成流程

### 整体流程图

```
GitHub仓库 
    ↓
克隆到本地 
    ↓
代码结构分析 (RepositoryAnalyzer)
    ↓
业务规则提取 (BusinessRuleExtractor)
    ↓
问答对生成 (QAGenerator)
    ├─ 代码搜索类
    ├─ 功能理解类
    ├─ 实现细节类
    └─ 最佳实践类
    ↓
数据增强（代码上下文、元数据）
    ↓
质量验证 (DataValidator)
    ↓
格式转换 (FineTuneFormatter)
    ↓
输出训练数据
```

### 阶段1：代码仓分析

**执行模块**：`RepositoryAnalyzer`

**分析内容**：

1. **目录结构分析**
   - 遍历所有目录和文件
   - 识别模块目录（包含`__init__.py`的目录或常见模块目录如`src/`、`lib/`等）
   - 识别入口点文件（`main.py`、`app.py`、`server.py`等）
   - 过滤忽略的文件（`node_modules/`、`__pycache__/`等）

2. **代码元数据提取**
   - 解析Python代码的AST（抽象语法树）
   - 提取类定义：类名、方法列表、文件位置、行号
   - 提取函数定义：函数名、参数列表、文件位置、行号
   - 提取导入信息：导入的模块和包
   - 识别依赖关系：从导入语句提取依赖包

3. **语言分类**
   - 根据文件扩展名分类：`.py`→Python、`.java`→Java、`.js`→JavaScript等
   - 统计各语言的文件数量

**输出数据结构**：

```python
{
    'structure': {
        'root': '代码仓路径',
        'directories': ['目录列表'],
        'files': ['文件列表'],
        'modules': ['模块列表'],
        'entry_points': ['入口点文件列表']
    },
    'metadata': {
        'classes': {
            'file::ClassName': {
                'name': '类名',
                'file': '文件路径',
                'methods': ['方法列表'],
                'line': 行号
            }
        },
        'functions': {
            'file::function_name': {
                'name': '函数名',
                'file': '文件路径',
                'parameters': ['参数列表'],
                'line': 行号
            }
        },
        'imports': {
            'file_path': ['导入列表']
        },
        'dependencies': ['依赖包列表']
    },
    'languages': {
        'python': ['Python文件列表'],
        'java': ['Java文件列表'],
        ...
    },
    'statistics': {
        'total_files': 文件总数,
        'total_classes': 类总数,
        'total_functions': 函数总数,
        ...
    }
}
```

### 阶段2：业务规则提取

**执行模块**：`BusinessRuleExtractor`

**提取内容**：

1. **领域术语提取** (`domain_terms`)
   - 从类名和函数名中提取业务术语
   - 方法：拆分驼峰命名（`UserAuth` → `user`, `auth`）或下划线命名（`user_auth` → `user`, `auth`）
   - 过滤技术术语（`api`、`http`、`json`、`util`等）
   - 记录每个术语出现的位置（类、函数、文件）

2. **业务场景提取** (`business_scenarios`)
   - 从模块目录推断业务场景
   - 从Python文件的模块级文档字符串提取业务描述
   - 为每个场景分配置信度

3. **命名模式提取** (`naming_patterns`)
   - 统计类名前缀模式（如`User`、`Auth`等）
   - 统计函数名前缀模式（如`get_`、`create_`等）

4. **API模式提取** (`api_patterns`)
   - 识别包含API关键词的函数（`api`、`endpoint`、`route`、`get`、`post`等）
   - 记录API函数的位置和类型

5. **验证规则提取** (`validation_rules`)
   - 识别验证相关函数（`validate`、`check`、`verify`、`assert`等）

6. **工作流规则提取** (`workflow_rules`)
   - 识别工作流相关类（`workflow`、`process`、`pipeline`、`step`等）

**输出数据结构**：

```python
{
    'domain_terms': {
        'user': [
            {'type': 'class', 'name': 'UserAuth', 'file': 'auth/user_auth.py'},
            {'type': 'function', 'name': 'authenticate_user', 'file': 'auth/user_auth.py'}
        ],
        'auth': [...]
    },
    'business_scenarios': [
        {
            'name': 'auth',
            'type': 'module',
            'description': '业务模块: auth',
            'files': ['auth/...'],
            'confidence': 0.8
        }
    ],
    'naming_patterns': {
        'class_prefixes': {'User': 5, 'Auth': 3},
        'function_prefixes': {'get_': 10, 'create_': 8}
    },
    'api_patterns': [
        {'name': 'get_user', 'file': 'api/users.py', 'type': 'api_function'}
    ],
    'validation_rules': [...],
    'workflow_rules': [...]
}
```

### 阶段3：问答对生成

**执行模块**：`QAGenerator`

**生成策略**：

系统按4种问题类型生成问答对，每种类型分配 `num_samples // 4` 个样本：

#### 类型1：代码搜索类 (`code_search`)

**生成逻辑**：

1. **从领域术语生成**
   ```python
   for term, locations in domain_terms.items():
       question = f"如何在代码仓中查找{term}相关的功能？"
       
       # 构建答案：列出所有相关位置
       answer = f"{term}相关的功能位于以下位置：\n\n"
       for loc in locations[:5]:
           answer += f"- **{loc['name']}** ({loc['type']})\n"
           answer += f"  - 文件: {loc['file']}\n"
   ```

2. **从模块结构生成**
   ```python
   for module in modules:
       question = f"如何找到{module}模块的代码？"
       answer = f"{module}模块的代码位于以下文件：\n\n"
       for file_path in module_files[:10]:
           answer += f"- {file_path}\n"
   ```

**示例输出**：

```json
{
  "question": "如何在代码仓中查找user相关的功能？",
  "answer": "user相关的功能位于以下位置：\n\n- **UserAuth** (class)\n  - 文件: auth/user_auth.py\n- **authenticate_user** (function)\n  - 文件: auth/user_auth.py",
  "code_context": {
    "repository": "代码仓路径",
    "files": ["auth/user_auth.py"],
    "code_snippets": {
      "auth/user_auth.py": "class UserAuth:\n    def authenticate_user(self, username, password):\n        ..."
    }
  }
}
```

#### 类型2：功能理解类 (`function_understanding`)

**生成逻辑**：

```python
for func_info in functions:
    question = f"{func_name}函数的功能是什么？它是如何实现的？"
    
    answer = f"**{func_name}函数**\n\n"
    answer += f"- 文件位置: {func_info['file']}\n"
    answer += f"- 参数: {', '.join(func_info.get('parameters', []))}\n"
    answer += f"- 行号: {func_info.get('line', 'N/A')}\n\n"
    answer += "该函数的具体实现请查看源代码文件。"
```

**示例输出**：

```json
{
  "question": "authenticate_user函数的功能是什么？它是如何实现的？",
  "answer": "**authenticate_user函数**\n\n- 文件位置: auth/user_auth.py\n- 参数: username, password\n- 行号: 25\n\n该函数的具体实现请查看源代码文件。",
  "code_context": {
    "files": ["auth/user_auth.py"],
    "code_snippets": {...}
  }
}
```

#### 类型3：实现细节类 (`implementation_details`)

**生成逻辑**：

```python
for class_info in classes:
    question = f"{class_name}类的主要方法有哪些？"
    
    methods = class_info.get('methods', [])
    answer = f"**{class_name}类**的主要方法包括：\n\n"
    for method in methods:
        answer += f"- {method}\n"
    answer += f"\n该类定义在文件: {class_info['file']}"
```

**示例输出**：

```json
{
  "question": "UserAuth类的主要方法有哪些？",
  "answer": "**UserAuth类**的主要方法包括：\n\n- authenticate_user\n- generate_token\n- validate_token\n\n该类定义在文件: auth/user_auth.py"
}
```

#### 类型4：最佳实践类 (`best_practices`)

**生成逻辑**：

1. **从命名模式生成**
   ```python
   question = "代码仓中类的命名规范是什么？"
   answer = "根据代码分析，类的命名规范如下：\n\n"
   for prefix, count in naming_patterns['class_prefixes'].items():
       answer += f"- 以'{prefix}'开头的类有{count}个\n"
   ```

2. **从API模式生成**
   ```python
   for api_pattern in api_patterns:
       question = f"如何调用{api_pattern['name']}这个API？"
       answer = f"**{api_pattern['name']}**是一个API函数。\n\n"
       answer += f"- 文件位置: {api_pattern['file']}\n"
       answer += f"- 类型: {api_pattern['type']}\n"
   ```

### 阶段4：数据增强

**增强内容**：

1. **代码上下文嵌入**
   - 读取相关文件的代码片段（限制1000字符）
   - 记录文件路径和代码内容

2. **元数据添加**
   - `business_scenario`: 业务场景（从文件路径提取）
   - `question_type`: 问题类型
   - `difficulty`: 难度估算（基于答案长度：>500字符=hard，>200字符=medium，其他=easy）
   - `language`: 编程语言（从文件扩展名检测）
   - `generated_at`: 生成时间戳

3. **Trace信息**
   - `generation_method`: 生成方法（`rule_based`）
   - `confidence`: 置信度（默认0.8）

**完整数据结构**：

```json
{
  "id": "qa_abc12345",
  "question": "如何在代码仓中查找user相关的功能？",
  "answer": "...",
  "code_context": {
    "repository": "代码仓路径",
    "files": ["auth/user_auth.py"],
    "code_snippets": {
      "auth/user_auth.py": "代码片段..."
    }
  },
  "metadata": {
    "business_scenario": "auth",
    "question_type": "code_search",
    "difficulty": "medium",
    "language": "python",
    "generated_at": "2024-01-01T00:00:00Z"
  },
  "trace": {
    "generation_method": "rule_based",
    "confidence": 0.8
  }
}
```

---

## 场景2：设计方案生成流程

### 整体流程图

```
GitHub仓库 
    ↓
克隆到本地 
    ↓
代码结构分析 (RepositoryAnalyzer)
    ↓
架构模式选择 (DesignGenerator)
    ├─ 模块数量 >= 3 → 微服务架构
    ├─ 模块数量 >= 2 → 分层架构
    └─ 其他 → 单体架构
    ↓
设计方案生成
    ├─ 微服务架构设计
    ├─ 分层架构设计
    └─ 单体架构设计
    ↓
解决方案生成（实施步骤、Trace）
    ↓
格式转换 (FineTuneFormatter)
    ↓
输出训练数据
```

### 阶段1：代码仓结构分析

与场景1相同，使用`RepositoryAnalyzer`分析代码仓结构。

### 阶段2：架构模式选择

**执行模块**：`DesignGenerator._suggest_architecture()`

**选择逻辑**：

```python
modules = analysis['structure'].get('modules', [])

if len(modules) >= 3:
    return 'microservices'  # 微服务架构
elif len(modules) >= 2:
    return 'layered'        # 分层架构
else:
    return 'monolithic'     # 单体架构
```

用户也可以通过命令行参数手动指定架构模式。

### 阶段3：设计方案生成

#### 微服务架构设计 (`microservices`)

**生成逻辑**：

```python
services = []

# 为每个模块创建一个服务
for module in modules:
    module_files = [f for f in files if f.startswith(module)]
    
    service = {
        'name': f"{module}-service",
        'responsibility': f"处理{module}相关的业务逻辑",
        'files': module_files,
        'interfaces': identify_interfaces(module_files),  # 识别API接口
        'dependencies': identify_dependencies(module_files)  # 识别依赖
    }
    services.append(service)

design_proposal = {
    'architecture': 'microservices',
    'services': services,
    'design_patterns': ['API Gateway', 'Service Discovery'],
    'rationale': f"基于代码库的{len(modules)}个模块，建议拆分为{len(services)}个微服务。"
}
```

**接口识别逻辑**：

```python
def identify_interfaces(files):
    interfaces = []
    for file_path in files:
        # 查找包含'api'、'endpoint'的函数
        for func_info in metadata['functions'].values():
            if func_info['file'] == file_path:
                if 'api' in func_info['name'].lower() or 'endpoint' in func_info['name'].lower():
                    interfaces.append(func_info['name'])
    return interfaces
```

**依赖识别逻辑**：

```python
def identify_dependencies(files):
    dependencies = set()
    for file_path in files:
        imports = metadata['imports'].get(file_path, [])
        for imp in imports:
            dep = imp.split('.')[0]  # 提取包名
            dependencies.add(dep)
    return list(dependencies)
```

**示例输出**：

```json
{
  "design_proposal": {
    "architecture": "microservices",
    "services": [
      {
        "name": "auth-service",
        "responsibility": "处理auth相关的业务逻辑",
        "files": ["auth/user_auth.py", "auth/token_manager.py"],
        "interfaces": ["authenticate_user", "generate_token"],
        "dependencies": ["flask", "jwt"]
      },
      {
        "name": "payment-service",
        "responsibility": "处理payment相关的业务逻辑",
        "files": ["payment/payment_processor.py"],
        "interfaces": ["process_payment"],
        "dependencies": ["stripe"]
      }
    ],
    "design_patterns": ["API Gateway", "Service Discovery"],
    "rationale": "基于代码库的2个模块，建议拆分为2个微服务。每个服务对应一个业务模块，保持清晰的边界。"
  }
}
```

#### 分层架构设计 (`layered`)

**生成逻辑**：

```python
layers = {
    'presentation': [],  # 表示层
    'business': [],      # 业务层
    'data': []          # 数据层
}

# 根据文件路径关键词分类
for file_path in files:
    if any(keyword in file_path.lower() for keyword in ['api', 'controller', 'route']):
        layers['presentation'].append(file_path)
    elif any(keyword in file_path.lower() for keyword in ['model', 'entity', 'dao']):
        layers['data'].append(file_path)
    else:
        layers['business'].append(file_path)

design_proposal = {
    'architecture': 'layered',
    'layers': layers,
    'design_patterns': ['Layered Architecture', 'Dependency Injection'],
    'rationale': '采用分层架构，将代码组织为表示层、业务层和数据层。'
}
```

#### 单体架构设计 (`monolithic`)

**生成逻辑**：

```python
design_proposal = {
    'architecture': 'monolithic',
    'layers': ['presentation', 'business', 'data'],
    'modules': modules,
    'design_patterns': ['MVC', 'Repository Pattern'],
    'rationale': '当前代码库适合采用单体架构，通过分层设计组织代码。'
}
```

### 阶段4：解决方案生成

**执行模块**：`DesignGenerator._generate_solution()`

**生成内容**：

1. **实施步骤** (`steps`)
   - 为微服务架构：为每个服务生成创建独立项目的步骤
   - 为其他架构：生成重构代码结构的步骤

2. **实施Trace** (`implementation_trace`)
   - 记录分析过程
   - 记录设计决策

**示例输出**：

```json
{
  "solution": {
    "steps": [
      {
        "step": 1,
        "action": "创建独立的auth-service项目",
        "files_affected": ["auth/user_auth.py", "auth/token_manager.py"],
        "code_changes": "将auth-service相关的代码迁移到新项目"
      },
      {
        "step": 2,
        "action": "创建独立的payment-service项目",
        "files_affected": ["payment/payment_processor.py"],
        "code_changes": "将payment-service相关的代码迁移到新项目"
      },
      {
        "step": 3,
        "action": "实现API Gateway统一入口",
        "files_affected": [],
        "code_changes": "创建API Gateway服务，统一管理所有服务的路由"
      }
    ],
    "implementation_trace": [
      {
        "timestamp": "2024-01-01T00:00:00Z",
        "action": "analyze_structure",
        "result": "identified_2_modules"
      },
      {
        "timestamp": "2024-01-01T00:00:00Z",
        "action": "generate_design",
        "result": "created_microservices_design"
      }
    ]
  }
}
```

### 阶段5：Trace生成

**执行模块**：`DesignGenerator._generate_trace()`

**生成内容**：

记录设计决策的推理过程，包括：
- 代码仓结构分析结果
- 架构模式选择理由
- 服务设计决策

**示例输出**：

```json
{
  "trace": [
    {
      "timestamp": "2024-01-01T00:00:00Z",
      "action": "analyze_repository_structure",
      "result": {
        "modules_count": 2,
        "modules": ["auth", "payment"]
      }
    },
    {
      "timestamp": "2024-01-01T00:00:00Z",
      "action": "select_architecture",
      "result": {
        "architecture": "microservices",
        "reason": "基于2个模块的结构选择microservices架构"
      }
    },
    {
      "timestamp": "2024-01-01T00:00:00Z",
      "action": "design_services",
      "result": {
        "services_count": 2,
        "services": ["auth-service", "payment-service"]
      }
    }
  ]
}
```

---

## 数据格式转换

**执行模块**：`FineTuneFormatter`

系统支持将原始数据转换为多种大模型微调格式：

### 支持的格式

1. **Alpaca格式**：`instruction` / `input` / `output`
2. **ChatML格式**：`messages` 数组（system/user/assistant）
3. **ShareGPT格式**：`conversations` 数组
4. **LLaMA-Factory格式**：兼容LLaMA-Factory框架

### 转换逻辑

#### 问答对 → Alpaca格式

```python
{
  "instruction": "基于以下代码库上下文回答问题。\n\n代码库结构：\n- auth/user_auth.py: 包含UserAuth类\n\n相关代码片段：\n```python\n# auth/user_auth.py\nclass UserAuth:\n    ...\n```",
  "input": "如何在代码仓中查找user相关的功能？",
  "output": "user相关的功能位于以下位置：\n\n- **UserAuth** (class)\n  - 文件: auth/user_auth.py"
}
```

#### 设计方案 → Alpaca格式

```python
{
  "instruction": "基于以下代码库结构，设计一个新的架构方案。\n\n当前代码库结构：\n- auth/: 5个文件\n- payment/: 3个文件",
  "input": "请基于当前代码库结构，设计一个架构方案，并说明设计理由和实施步骤。",
  "output": "## 微服务架构设计方案\n\n### 1. 架构概述\n...\n\n### 2. 服务设计\n...\n\n### 3. 设计理由\n...\n\n### 4. 实施步骤\n..."
}
```

#### 问答对 → ChatML格式

```python
{
  "messages": [
    {
      "role": "system",
      "content": "你是一个专业的代码库助手，能够基于代码库上下文回答问题。\n\n以下是代码库的结构：\n- auth/user_auth.py: UserAuth类"
    },
    {
      "role": "user",
      "content": "如何在代码仓中查找user相关的功能？"
    },
    {
      "role": "assistant",
      "content": "user相关的功能位于以下位置：\n\n- **UserAuth** (class)\n  - 文件: auth/user_auth.py"
    }
  ]
}
```

---

## 质量保证机制

### 数据验证

**执行模块**：`DataValidator`

**验证内容**：

1. **必需字段检查**
   - 问答对：检查`question`、`answer`字段
   - 设计方案：检查`design_proposal`、`solution`字段

2. **内容完整性检查**
   - 问题不为空
   - 答案不为空
   - 答案长度合理（>50字符）

3. **代码路径验证**
   - 验证`code_context`中的文件路径是否存在
   - 验证设计方案中的模块路径是否存在

4. **质量评分**

**评分标准**：

```python
score = 0.0

# 问题长度（10%）
if 10 <= len(question) <= 200:
    score += 0.1

# 答案长度（20%）
if 50 <= len(answer) <= 2000:
    score += 0.2
elif len(answer) > 2000:
    score += 0.1  # 答案过长扣分

# 代码上下文完整性（30%）
if code_context.get('files'):
    score += 0.15
if code_context.get('code_snippets'):
    score += 0.15

# 元数据完整性（20%）
if metadata.get('business_scenario'):
    score += 0.1
if metadata.get('question_type'):
    score += 0.1

# 答案相关性（20%）
# 检查答案中是否包含问题中的关键词
matched_keywords = sum(1 for kw in keywords if kw in answer)
if keywords:
    score += 0.2 * (matched_keywords / len(keywords))
```

**默认质量阈值**：0.6（低于此分数的数据会被过滤）

### 数据去重

**执行模块**：`DataManager.deduplicate()`

**去重逻辑**：

- 基于`id`字段去重
- 如果没有`id`字段，使用内容hash去重

---

## 数据生成示例

### 完整示例：问答对生成

**输入**：代码库包含以下结构
```
auth/
  ├── user_auth.py (包含UserAuth类和authenticate_user函数)
  └── token_manager.py
payment/
  └── payment_processor.py
```

**生成过程**：

1. **代码分析**：
   - 识别2个模块：`auth`、`payment`
   - 提取类：`UserAuth`
   - 提取函数：`authenticate_user`、`generate_token`、`process_payment`

2. **规则提取**：
   - 领域术语：`user`、`auth`、`token`、`payment`
   - 业务场景：`auth`模块、`payment`模块

3. **问答对生成**（示例）：
   ```json
   {
     "id": "qa_001",
     "question": "如何在代码仓中查找user相关的功能？",
     "answer": "user相关的功能位于以下位置：\n\n- **UserAuth** (class)\n  - 文件: auth/user_auth.py\n- **authenticate_user** (function)\n  - 文件: auth/user_auth.py",
     "code_context": {
       "repository": "/path/to/repo",
       "files": ["auth/user_auth.py"],
       "code_snippets": {
         "auth/user_auth.py": "class UserAuth:\n    def authenticate_user(self, username, password):\n        # 实现代码..."
       }
     },
     "metadata": {
       "business_scenario": "auth",
       "question_type": "code_search",
       "difficulty": "medium",
       "language": "python",
       "generated_at": "2024-01-01T00:00:00Z"
     }
   }
   ```

### 完整示例：设计方案生成

**输入**：同上代码库

**生成过程**：

1. **架构选择**：模块数量=2，选择`layered`架构

2. **设计方案生成**：
   ```json
   {
     "id": "design_001",
     "title": "基于代码仓结构的分层架构设计方案",
     "design_proposal": {
       "architecture": "layered",
       "layers": {
         "presentation": [],
         "business": ["auth/user_auth.py", "payment/payment_processor.py"],
         "data": []
       },
       "design_patterns": ["Layered Architecture", "Dependency Injection"],
       "rationale": "采用分层架构，将代码组织为表示层、业务层和数据层。"
     },
     "solution": {
       "steps": [
         {
           "step": 1,
           "action": "重构代码结构",
           "files_affected": [],
           "code_changes": "按照设计方案重新组织代码结构"
         }
       ]
     }
   }
   ```

---

## 总结

### 数据生成的核心优势

1. **完全自动化**：无需人工标注，基于代码结构自动生成
2. **高质量**：包含代码上下文，答案准确可靠
3. **多样性**：多种问题类型和架构模式
4. **可扩展**：易于添加新的生成规则和格式

### 适用场景

- **代码库问答**：训练模型回答关于代码库的问题
- **架构设计**：训练模型基于代码库结构设计新架构
- **代码理解**：帮助模型理解代码库的组织结构

### 注意事项

1. **代码质量依赖**：生成的数据质量依赖于代码库的结构清晰度
2. **语言支持**：目前主要支持Python，其他语言的支持在扩展中
3. **规模限制**：大代码库可能需要较长的处理时间

---

## 附录：关键参数说明

### 问答对生成参数

- `num_samples`: 生成数量（默认10000）
- `question_types`: 问题类型列表（默认4种）
- `min_confidence`: 最小置信度（默认0.7）

### 设计方案生成参数

- `architecture`: 架构模式（`microservices`、`monolithic`、`layered`）
- `num_proposals`: 生成数量（默认1）

### 质量验证参数

- `min_score`: 最小质量分数（默认0.6）
- `check_code_paths`: 是否检查代码路径（默认True）
- `sample_rate`: 采样验证比例（默认0.1）

---

**文档版本**：1.0  
**最后更新**：2024-01-01

