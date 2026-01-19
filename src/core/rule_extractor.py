"""
业务规则提取器模块
从代码注释、文档、命名规范中提取业务规则
"""

import re
import ast
import warnings
from pathlib import Path
from typing import Dict, List, Any, Set, Optional
from collections import defaultdict


class BusinessRuleExtractor:
    """业务规则提取器类"""
    
    def __init__(self, repo_analyzer):
        """
        初始化规则提取器
        
        Args:
            repo_analyzer: RepositoryAnalyzer实例
        """
        self.repo_analyzer = repo_analyzer
        self.repo_path = Path(repo_analyzer.repo_path)
    
    def extract_rules(self) -> Dict[str, Any]:
        """
        提取业务规则
        
        Returns:
            规则字典
        """
        rules = {
            'domain_terms': self._extract_domain_terms(),
            'business_scenarios': self._extract_business_scenarios(),
            'naming_patterns': self._extract_naming_patterns(),
            'api_patterns': self._extract_api_patterns(),
            'validation_rules': self._extract_validation_rules(),
            'workflow_rules': self._extract_workflow_rules()
        }
        
        return rules
    
    def _extract_domain_terms(self) -> Dict[str, List[str]]:
        """提取领域术语"""
        domain_terms = defaultdict(list)
        
        # 从类名和函数名提取
        metadata = self.repo_analyzer._code_metadata
        if metadata:
            # 从类名提取
            for class_key, class_info in metadata.get('classes', {}).items():
                class_name = class_info['name']
                terms = self._extract_terms_from_name(class_name)
                for term in terms:
                    domain_terms[term].append({
                        'type': 'class',
                        'name': class_name,
                        'file': class_info['file']
                    })
            
            # 从函数名提取
            for func_key, func_info in metadata.get('functions', {}).items():
                func_name = func_info['name']
                terms = self._extract_terms_from_name(func_name)
                for term in terms:
                    domain_terms[term].append({
                        'type': 'function',
                        'name': func_name,
                        'file': func_info['file']
                    })
        
        return dict(domain_terms)
    
    def _extract_business_scenarios(self) -> List[Dict[str, Any]]:
        """提取业务场景"""
        scenarios = []
        
        # 从目录结构推断业务场景
        structure = self.repo_analyzer._structure
        if structure:
            for module in structure.get('modules', []):
                scenario = {
                    'name': module,
                    'type': 'module',
                    'description': f"业务模块: {module}",
                    'files': [f for f in structure.get('files', []) if f.startswith(module)],
                    'confidence': 0.8
                }
                scenarios.append(scenario)
        
        # 从注释中提取业务场景描述
        python_files = self.repo_analyzer._files_by_language.get('python', []) if self.repo_analyzer._files_by_language else []
        
        for file_path in python_files[:50]:  # 限制处理文件数量
            full_path = self.repo_path / file_path
            if not full_path.exists():
                continue
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 提取模块级文档字符串
                docstring = self._extract_module_docstring(content)
                if docstring:
                    scenario = {
                        'name': Path(file_path).stem,
                        'type': 'documented_module',
                        'description': docstring[:200],  # 限制长度
                        'files': [file_path],
                        'confidence': 0.7
                    }
                    scenarios.append(scenario)
            except Exception:
                pass
        
        return scenarios
    
    def _extract_naming_patterns(self) -> Dict[str, Any]:
        """提取命名模式"""
        patterns = {
            'class_prefixes': defaultdict(int),
            'function_prefixes': defaultdict(int),
            'variable_patterns': defaultdict(int)
        }
        
        metadata = self.repo_analyzer._code_metadata
        if metadata:
            # 分析类名前缀
            for class_info in metadata.get('classes', {}).values():
                class_name = class_info['name']
                prefix = self._get_prefix(class_name)
                if prefix:
                    patterns['class_prefixes'][prefix] += 1
            
            # 分析函数名前缀
            for func_info in metadata.get('functions', {}).values():
                func_name = func_info['name']
                prefix = self._get_prefix(func_name)
                if prefix:
                    patterns['function_prefixes'][prefix] += 1
        
        return {
            'class_prefixes': dict(patterns['class_prefixes']),
            'function_prefixes': dict(patterns['function_prefixes'])
        }
    
    def _extract_api_patterns(self) -> List[Dict[str, Any]]:
        """提取API模式"""
        api_patterns = []
        
        metadata = self.repo_analyzer._code_metadata
        if metadata:
            # 查找可能的API端点（函数名包含特定模式）
            api_keywords = ['get', 'post', 'put', 'delete', 'api', 'endpoint', 'route']
            
            for func_info in metadata.get('functions', {}).values():
                func_name = func_info['name'].lower()
                
                for keyword in api_keywords:
                    if keyword in func_name:
                        api_patterns.append({
                            'name': func_info['name'],
                            'file': func_info['file'],
                            'type': 'api_function',
                            'pattern': keyword
                        })
                        break
        
        return api_patterns
    
    def _extract_validation_rules(self) -> List[Dict[str, Any]]:
        """提取验证规则"""
        validation_rules = []
        
        # 从函数名和注释中查找验证相关代码
        metadata = self.repo_analyzer._code_metadata
        if metadata:
            validation_keywords = ['validate', 'check', 'verify', 'assert', 'require']
            
            for func_info in metadata.get('functions', {}).values():
                func_name = func_info['name'].lower()
                
                for keyword in validation_keywords:
                    if keyword in func_name:
                        validation_rules.append({
                            'name': func_info['name'],
                            'file': func_info['file'],
                            'type': 'validation_function'
                        })
                        break
        
        return validation_rules
    
    def _extract_workflow_rules(self) -> List[Dict[str, Any]]:
        """提取工作流规则"""
        workflow_rules = []
        
        # 从函数名和类名中查找工作流相关代码
        metadata = self.repo_analyzer._code_metadata
        if metadata:
            workflow_keywords = ['workflow', 'process', 'pipeline', 'step', 'stage', 'state']
            
            for class_info in metadata.get('classes', {}).values():
                class_name = class_info['name'].lower()
                
                for keyword in workflow_keywords:
                    if keyword in class_name:
                        workflow_rules.append({
                            'name': class_info['name'],
                            'file': class_info['file'],
                            'type': 'workflow_class',
                            'methods': class_info.get('methods', [])
                        })
                        break
        
        return workflow_rules
    
    def _extract_terms_from_name(self, name: str) -> List[str]:
        """从名称中提取术语"""
        terms = []
        
        # 驼峰命名拆分
        parts = re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z]|$)', name)
        
        # 下划线命名拆分
        if not parts:
            parts = name.split('_')
        
        # 过滤常见技术术语
        technical_terms = {'api', 'http', 'json', 'db', 'sql', 'util', 'helper', 'manager', 'handler'}
        
        for part in parts:
            part_lower = part.lower()
            if len(part) > 2 and part_lower not in technical_terms:
                terms.append(part_lower)
        
        return terms
    
    def _extract_module_docstring(self, content: str) -> Optional[str]:
        """提取模块文档字符串"""
        try:
            # 抑制SyntaxWarning（如无效转义序列）
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', category=SyntaxWarning)
                tree = ast.parse(content)
            if tree.body and isinstance(tree.body[0], ast.Expr):
                if isinstance(tree.body[0].value, ast.Str):
                    return tree.body[0].value.s
                elif isinstance(tree.body[0].value, ast.Constant):
                    return tree.body[0].value.value
        except Exception:
            pass
        
        return None
    
    def _get_prefix(self, name: str, min_length: int = 3) -> Optional[str]:
        """获取名称前缀"""
        # 驼峰命名：取第一个单词
        match = re.match(r'^([A-Z][a-z]+)', name)
        if match:
            prefix = match.group(1).lower()
            if len(prefix) >= min_length:
                return prefix
        
        # 下划线命名：取第一个部分
        parts = name.split('_')
        if parts and len(parts[0]) >= min_length:
            return parts[0].lower()
        
        return None

