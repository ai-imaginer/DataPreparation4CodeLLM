"""
代码仓分析器模块
负责解析代码仓结构、提取代码元数据
"""

import os
import ast
import warnings
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from collections import defaultdict
import fnmatch


class RepositoryAnalyzer:
    """代码仓分析器类"""
    
    def __init__(self, repo_path: str, ignore_patterns: Optional[List[str]] = None,
                 max_file_size: int = 1048576):
        """
        初始化分析器
        
        Args:
            repo_path: 代码仓本地路径
            ignore_patterns: 忽略的文件模式列表
            max_file_size: 最大文件大小（字节）
        """
        self.repo_path = Path(repo_path)
        self.ignore_patterns = ignore_patterns or []
        self.max_file_size = max_file_size
        
        # 分析结果缓存
        self._structure: Optional[Dict[str, Any]] = None
        self._files_by_language: Optional[Dict[str, List[str]]] = None
        self._code_metadata: Optional[Dict[str, Any]] = None
    
    def analyze(self) -> Dict[str, Any]:
        """
        执行完整分析
        
        Returns:
            分析结果字典
        """
        if self._structure is None:
            self._structure = self._analyze_structure()
        
        if self._files_by_language is None:
            self._files_by_language = self._analyze_languages()
        
        if self._code_metadata is None:
            self._code_metadata = self._extract_code_metadata()
        
        return {
            'structure': self._structure,
            'languages': self._files_by_language,
            'metadata': self._code_metadata,
            'statistics': self._calculate_statistics()
        }
    
    def _analyze_structure(self) -> Dict[str, Any]:
        """分析代码仓结构"""
        structure = {
            'root': str(self.repo_path),
            'directories': [],
            'files': [],
            'modules': [],
            'entry_points': []
        }
        
        # 遍历目录
        for root, dirs, files in os.walk(self.repo_path):
            # 过滤忽略的目录
            dirs[:] = [d for d in dirs if not self._should_ignore(os.path.join(root, d))]
            
            rel_root = os.path.relpath(root, self.repo_path)
            
            # 记录目录
            if rel_root != '.':
                structure['directories'].append(rel_root.replace('\\', '/'))
            
            # 记录文件
            for file in files:
                file_path = os.path.join(rel_root, file).replace('\\', '/')
                if not self._should_ignore(file_path):
                    structure['files'].append(file_path)
                    
                    # 识别入口点
                    if self._is_entry_point(file):
                        structure['entry_points'].append(file_path)
        
        # 识别模块（目录级别的模块）
        structure['modules'] = self._identify_modules(structure['directories'])
        
        return structure
    
    def _analyze_languages(self) -> Dict[str, List[str]]:
        """分析编程语言分布"""
        language_extensions = {
            'python': ['.py'],
            'java': ['.java'],
            'javascript': ['.js', '.jsx'],
            'typescript': ['.ts', '.tsx'],
            'go': ['.go'],
            'cpp': ['.cpp', '.cc', '.cxx', '.hpp', '.h'],
            'c': ['.c', '.h'],
            'rust': ['.rs'],
            'ruby': ['.rb'],
            'php': ['.php'],
            'swift': ['.swift'],
            'kotlin': ['.kt'],
            'scala': ['.scala']
        }
        
        files_by_language = defaultdict(list)
        
        for file_path in self._get_all_files():
            ext = Path(file_path).suffix.lower()
            
            for lang, extensions in language_extensions.items():
                if ext in extensions:
                    files_by_language[lang].append(file_path)
                    break
        
        return dict(files_by_language)
    
    def _extract_code_metadata(self) -> Dict[str, Any]:
        """提取代码元数据"""
        metadata = {
            'classes': {},
            'functions': {},
            'imports': {},
            'dependencies': set()
        }
        
        # 主要分析Python代码
        python_files = self._files_by_language.get('python', []) if self._files_by_language else []
        
        for file_path in python_files:
            full_path = self.repo_path / file_path
            
            if not full_path.exists():
                continue
            
            # 检查文件大小
            if full_path.stat().st_size > self.max_file_size:
                continue
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 解析AST
                try:
                    # 抑制SyntaxWarning（如无效转义序列）
                    with warnings.catch_warnings():
                        warnings.filterwarnings('ignore', category=SyntaxWarning)
                        tree = ast.parse(content, filename=file_path)
                    file_metadata = self._extract_file_metadata(tree, file_path)
                    
                    # 合并元数据
                    metadata['classes'].update(file_metadata['classes'])
                    metadata['functions'].update(file_metadata['functions'])
                    metadata['imports'][file_path] = file_metadata['imports']
                    metadata['dependencies'].update(file_metadata['dependencies'])
                except SyntaxError:
                    # 忽略语法错误
                    pass
            except Exception as e:
                print(f"警告: 解析文件失败 {file_path}: {e}")
        
        # 转换set为list以便JSON序列化
        metadata['dependencies'] = list(metadata['dependencies'])
        
        return metadata
    
    def _extract_file_metadata(self, tree: ast.AST, file_path: str) -> Dict[str, Any]:
        """从AST提取文件元数据"""
        metadata = {
            'classes': {},
            'functions': {},
            'imports': [],
            'dependencies': set()
        }
        
        for node in ast.walk(tree):
            # 提取类定义
            if isinstance(node, ast.ClassDef):
                methods = [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                metadata['classes'][f"{file_path}::{node.name}"] = {
                    'name': node.name,
                    'file': file_path,
                    'methods': methods,
                    'line': node.lineno
                }
            
            # 提取函数定义
            elif isinstance(node, ast.FunctionDef):
                params = [arg.arg for arg in node.args.args]
                metadata['functions'][f"{file_path}::{node.name}"] = {
                    'name': node.name,
                    'file': file_path,
                    'parameters': params,
                    'line': node.lineno
                }
            
            # 提取导入
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        metadata['imports'].append(alias.name)
                        metadata['dependencies'].add(alias.name.split('.')[0])
                else:
                    if node.module:
                        metadata['imports'].append(node.module)
                        metadata['dependencies'].add(node.module.split('.')[0])
        
        metadata['dependencies'] = set(metadata['dependencies'])
        
        return metadata
    
    def _identify_modules(self, directories: List[str]) -> List[str]:
        """识别模块目录"""
        modules = []
        
        # 查找包含__init__.py的目录（Python模块）
        for directory in directories:
            init_file = self.repo_path / directory / '__init__.py'
            if init_file.exists():
                modules.append(directory)
        
        # 查找其他明显的模块目录（如src/, lib/, app/等）
        common_module_dirs = ['src', 'lib', 'app', 'modules', 'packages']
        for directory in directories:
            dir_name = os.path.basename(directory)
            if dir_name in common_module_dirs:
                if directory not in modules:
                    modules.append(directory)
        
        return sorted(modules)
    
    def _calculate_statistics(self) -> Dict[str, Any]:
        """计算统计信息"""
        stats = {
            'total_files': len(self._structure['files']) if self._structure else 0,
            'total_directories': len(self._structure['directories']) if self._structure else 0,
            'total_modules': len(self._structure['modules']) if self._structure else 0,
            'files_by_language': {
                lang: len(files) 
                for lang, files in (self._files_by_language or {}).items()
            },
            'total_classes': len(self._code_metadata['classes']) if self._code_metadata else 0,
            'total_functions': len(self._code_metadata['functions']) if self._code_metadata else 0
        }
        
        return stats
    
    def _should_ignore(self, path: str) -> bool:
        """检查路径是否应该被忽略"""
        path_str = path.replace('\\', '/')
        
        for pattern in self.ignore_patterns:
            if fnmatch.fnmatch(path_str, pattern) or fnmatch.fnmatch(os.path.basename(path_str), pattern):
                return True
        
        return False
    
    def _get_all_files(self) -> List[str]:
        """获取所有文件列表"""
        files = []
        
        for root, dirs, filenames in os.walk(self.repo_path):
            dirs[:] = [d for d in dirs if not self._should_ignore(os.path.join(root, d))]
            
            for filename in filenames:
                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, self.repo_path).replace('\\', '/')
                
                if not self._should_ignore(rel_path):
                    files.append(rel_path)
        
        return files
    
    def _is_entry_point(self, filename: str) -> bool:
        """判断是否是入口点文件"""
        entry_point_names = [
            'main.py', 'app.py', 'run.py', 'server.py',
            'index.js', 'app.js', 'server.js',
            'main.java', 'Application.java',
            'main.go'
        ]
        
        return filename.lower() in entry_point_names
    
    def get_dependencies(self) -> List[str]:
        """获取依赖列表"""
        if self._code_metadata is None:
            self._code_metadata = self._extract_code_metadata()
        
        return self._code_metadata.get('dependencies', [])

