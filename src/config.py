"""
配置管理模块
负责加载和管理系统配置
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv


class Config:
    """配置管理类"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置
        
        Args:
            config_path: 配置文件路径，如果为None则使用默认路径
        """
        # 加载环境变量
        load_dotenv()
        
        # 确定配置文件路径
        if config_path is None:
            config_path = os.path.join(
                Path(__file__).parent.parent,
                "config.yaml"
            )
        
        self.config_path = config_path
        self._config: Dict[str, Any] = {}
        self.load_config()
    
    def load_config(self) -> None:
        """加载配置文件"""
        # 如果配置文件不存在，使用默认配置
        if not os.path.exists(self.config_path):
            self._config = self._get_default_config()
            return
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}
        except Exception as e:
            print(f"警告: 加载配置文件失败: {e}，使用默认配置")
            self._config = self._get_default_config()
        
        # 从环境变量覆盖配置
        self._override_from_env()
    
    def _override_from_env(self) -> None:
        """从环境变量覆盖配置"""
        # GitHub token
        if os.getenv('GITHUB_TOKEN'):
            if 'github' not in self._config:
                self._config['github'] = {}
            self._config['github']['token'] = os.getenv('GITHUB_TOKEN')
        
        # LLM API key
        if os.getenv('OPENAI_API_KEY'):
            if 'llm' not in self._config:
                self._config['llm'] = {}
            self._config['llm']['api_key'] = os.getenv('OPENAI_API_KEY')
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            'github': {
                'token': '',
                'timeout': 30,
                'max_retries': 3
            },
            'code_analysis': {
                'supported_languages': ['python', 'java', 'javascript', 'go', 'typescript'],
                'max_file_size': 1048576,
                'ignore_patterns': [
                    '**/node_modules/**',
                    '**/__pycache__/**',
                    '**/.git/**',
                    '**/dist/**',
                    '**/build/**'
                ]
            },
            'scenario1': {
                'num_samples': 100,
                'question_types': [
                    'code_search',
                    'function_understanding',
                    'implementation_details',
                    'best_practices'
                ],
                'difficulty_levels': ['easy', 'medium', 'hard'],
                'min_confidence': 0.7
            },
            'scenario2': {
                'architecture_patterns': [
                    'microservices',
                    'monolithic',
                    'layered',
                    'mvc'
                ],
                'design_patterns': [
                    'factory',
                    'observer',
                    'strategy',
                    'singleton'
                ],
                'min_complexity': 'low',
                'max_complexity': 'high'
            },
            'validation': {
                'enable_auto_validation': True,
                'check_code_paths': True,
                'check_syntax': True,
                'sample_rate': 0.1
            },
            'output': {
                'default_format': 'jsonl',
                'output_dir': 'data/output',
                'cache_dir': 'data/cache',
                'include_metadata': True,
                'include_trace': True
            },
            'llm': {
                'provider': 'openai',
                'model': 'gpt-3.5-turbo',
                'api_key': '',
                'temperature': 0.7,
                'max_tokens': 2000
            },
            'logging': {
                'level': 'INFO',
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                'file': 'logs/system.log'
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值，支持点号分隔的嵌套键
        
        Args:
            key: 配置键，支持点号分隔，如 'github.token'
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any) -> None:
        """
        设置配置值，支持点号分隔的嵌套键
        
        Args:
            key: 配置键，支持点号分隔
            value: 配置值
        """
        keys = key.split('.')
        config = self._config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def save(self, path: Optional[str] = None) -> None:
        """
        保存配置到文件
        
        Args:
            path: 保存路径，如果为None则使用当前配置路径
        """
        save_path = path or self.config_path
        
        # 确保目录存在
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        
        with open(save_path, 'w', encoding='utf-8') as f:
            yaml.dump(self._config, f, allow_unicode=True, default_flow_style=False)
    
    @property
    def github_token(self) -> str:
        """获取GitHub token"""
        return self.get('github.token', '')
    
    @property
    def output_dir(self) -> str:
        """获取输出目录"""
        return self.get('output.output_dir', 'data/output')
    
    @property
    def cache_dir(self) -> str:
        """获取缓存目录"""
        return self.get('output.cache_dir', 'data/cache')


# 全局配置实例
_config_instance: Optional[Config] = None


def get_config(config_path: Optional[str] = None) -> Config:
    """
    获取全局配置实例（单例模式）
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        Config实例
    """
    global _config_instance
    
    if _config_instance is None:
        _config_instance = Config(config_path)
    
    return _config_instance

