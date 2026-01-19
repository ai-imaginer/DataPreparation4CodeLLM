# ZIP文件支持说明

## 概述

系统现在支持多种方式获取代码库：
1. **Git Clone**（默认方式）：使用git克隆仓库
2. **ZIP文件下载**：从GitHub下载zip文件并解压
3. **本地ZIP文件**：直接使用本地zip文件
4. **ZIP URL**：从URL下载zip文件

## 支持的输入格式

### 1. GitHub仓库路径（Git Clone）
```bash
python src/main.py scenario1 --repository owner/repo --output output.jsonl
```
示例：
```bash
python src/main.py scenario1 --repository facebook/react --output react_qa.jsonl
```

### 2. GitHub ZIP下载URL
```bash
python src/main.py scenario1 --repository https://github.com/owner/repo/archive/refs/heads/main.zip --output output.jsonl
```

### 3. 本地ZIP文件路径
```bash
python src/main.py scenario1 --repository /path/to/repo.zip --output output.jsonl
```

## 自动检测机制

系统会自动检测输入类型：

1. **如果输入是文件路径且以`.zip`结尾** → 作为本地zip文件处理
2. **如果输入是HTTP/HTTPS URL且以`.zip`结尾** → 作为zip URL下载
3. **如果git clone失败** → 自动尝试zip方式下载
4. **其他情况** → 使用git clone

## 使用示例

### 示例1：使用本地ZIP文件

```bash
# 下载zip文件到本地
# 然后使用本地路径
python src/main.py scenario1 \
    --repository ./downloads/react-main.zip \
    --output react_qa.jsonl \
    --num-samples 50
```

### 示例2：使用GitHub ZIP URL

```bash
python src/main.py scenario1 \
    --repository https://github.com/facebook/react/archive/refs/heads/main.zip \
    --output react_qa.jsonl \
    --num-samples 50
```

### 示例3：强制使用ZIP方式（即使git可用）

如果需要强制使用zip方式，可以修改代码或使用zip URL：

```bash
# 使用zip URL强制zip方式
python src/main.py scenario1 \
    --repository https://github.com/owner/repo/archive/refs/heads/main.zip \
    --output output.jsonl
```

## 实现细节

### ZIP文件处理流程

1. **检测输入类型**
   - 检查是否是文件路径
   - 检查是否是URL
   - 检查文件扩展名

2. **下载ZIP文件**（如果是URL）
   - 支持GitHub的zip下载URL格式
   - 自动尝试main分支，失败则尝试master分支
   - 支持token认证（私有仓库）

3. **解压ZIP文件**
   - 解压到临时目录
   - 自动处理GitHub zip文件的顶层目录结构
   - 清理zip文件

4. **返回解压路径**
   - 返回解压后的代码库路径
   - 后续分析与git clone方式相同

### 关键方法

#### `clone_repository()` - 主入口方法
```python
def clone_repository(self, repo_path: str, local_path: Optional[str] = None, 
                    depth: Optional[int] = None, use_zip: bool = False) -> str:
    """
    支持多种输入格式：
    - owner/repo → git clone
    - /path/to/file.zip → 本地zip文件
    - https://.../file.zip → zip URL
    """
```

#### `_download_repository_as_zip()` - GitHub ZIP下载
```python
def _download_repository_as_zip(self, repo_path: str, 
                                local_path: Optional[str] = None) -> str:
    """
    从GitHub下载zip文件
    URL格式：https://github.com/{owner}/{repo}/archive/refs/heads/{branch}.zip
    """
```

#### `_extract_zip_file()` - ZIP解压
```python
def _extract_zip_file(self, zip_file_path: str, 
                     extract_path: Optional[str] = None) -> str:
    """
    解压zip文件
    自动处理GitHub zip文件的目录结构
    """
```

## 优势

### 1. 更快的下载速度
- ZIP文件通常比git clone更快
- 不需要完整的git历史记录

### 2. 更小的存储空间
- 只包含当前代码，不包含git历史
- 适合只需要代码分析的场景

### 3. 更好的兼容性
- 不需要git工具
- 支持离线zip文件
- 支持各种zip来源

### 4. 自动降级
- git clone失败时自动尝试zip方式
- 提高成功率

## 注意事项

### 1. GitHub ZIP URL格式
GitHub的zip下载URL格式：
- Main分支：`https://github.com/{owner}/{repo}/archive/refs/heads/main.zip`
- Master分支：`https://github.com/{owner}/{repo}/archive/refs/heads/master.zip`
- 特定分支：`https://github.com/{owner}/{repo}/archive/refs/heads/{branch}.zip`

### 2. 私有仓库
如果使用私有仓库的zip URL，需要设置GitHub token：
```bash
export GITHUB_TOKEN="your_token"
```

### 3. 文件大小限制
- 大仓库的zip文件可能很大
- 确保有足够的磁盘空间和网络带宽

### 4. 临时文件清理
- 解压后的文件保存在临时目录
- 处理完成后会自动清理
- 如果程序异常退出，可能需要手动清理临时目录

## 故障排除

### 问题1：ZIP文件下载失败
**解决方案**：
- 检查网络连接
- 确认URL是否正确
- 对于私有仓库，确认token已设置

### 问题2：解压失败
**解决方案**：
- 检查zip文件是否完整
- 确认有足够的磁盘空间
- 检查文件权限

### 问题3：找不到代码文件
**解决方案**：
- GitHub的zip文件通常包含一个顶层目录（repo-name-main）
- 系统会自动处理，但如果仍有问题，检查解压后的目录结构

## 代码位置

相关代码文件：
- `src/integration/github_client.py` - GitHub客户端和ZIP处理
- `src/main.py` - 主程序入口，自动检测输入类型

## 更新日志

- **v1.0** (2024-01-01): 添加ZIP文件支持
  - 支持本地ZIP文件
  - 支持ZIP URL下载
  - 支持GitHub ZIP自动下载
  - 自动降级机制

