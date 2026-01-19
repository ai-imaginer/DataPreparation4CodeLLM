"""
数据管理模块
负责训练数据的存储、读取和管理
"""

import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Iterator
from datetime import datetime
import hashlib


class DataManager:
    """数据管理类"""
    
    def __init__(self, output_dir: str = "data/output", cache_dir: str = "data/cache"):
        """
        初始化数据管理器
        
        Args:
            output_dir: 输出目录
            cache_dir: 缓存目录
        """
        self.output_dir = Path(output_dir)
        self.cache_dir = Path(cache_dir)
        
        # 确保目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def save_qa_pairs(self, qa_pairs: List[Dict[str, Any]], 
                     filename: str = "qa_pairs.jsonl",
                     format: str = "jsonl") -> str:
        """
        保存问答对
        
        Args:
            qa_pairs: 问答对列表
            filename: 文件名（可以是相对路径或绝对路径）
            format: 格式（jsonl或json）
            
        Returns:
            保存的文件路径
        """
        # 如果filename是绝对路径，直接使用
        if os.path.isabs(filename):
            file_path = Path(filename)
        # 如果filename包含路径分隔符，使用filename作为相对路径
        elif os.sep in filename or '/' in filename:
            file_path = Path(filename)
        else:
            # 否则拼接output_dir
            file_path = self.output_dir / filename
        
        # 确保父目录存在
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        if format == "jsonl":
            with open(file_path, 'w', encoding='utf-8') as f:
                for qa in qa_pairs:
                    f.write(json.dumps(qa, ensure_ascii=False) + '\n')
        else:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(qa_pairs, f, ensure_ascii=False, indent=2)
        
        return str(file_path)
    
    def save_design_proposals(self, proposals: List[Dict[str, Any]],
                             filename: str = "design_proposals.json") -> str:
        """
        保存设计方案
        
        Args:
            proposals: 设计方案列表
            filename: 文件名（可以是相对路径或绝对路径）
            
        Returns:
            保存的文件路径
        """
        # 如果filename是绝对路径，直接使用
        if os.path.isabs(filename):
            file_path = Path(filename)
        # 如果filename包含路径分隔符，使用filename作为相对路径
        elif os.sep in filename or '/' in filename:
            file_path = Path(filename)
        else:
            # 否则，使用output_dir作为基础目录
            file_path = self.output_dir / filename
        
        # 确保父目录存在
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(proposals, f, ensure_ascii=False, indent=2)
        
        return str(file_path)
    
    def load_qa_pairs(self, file_path: str) -> List[Dict[str, Any]]:
        """
        加载问答对
        
        Args:
            file_path: 文件路径
            
        Returns:
            问答对列表
        """
        qa_pairs = []
        
        if file_path.endswith('.jsonl'):
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        qa_pairs.append(json.loads(line))
        else:
            with open(file_path, 'r', encoding='utf-8') as f:
                qa_pairs = json.load(f)
        
        return qa_pairs
    
    def load_design_proposals(self, file_path: str) -> List[Dict[str, Any]]:
        """
        加载设计方案
        
        Args:
            file_path: 文件路径
            
        Returns:
            设计方案列表
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def deduplicate(self, data: List[Dict[str, Any]], 
                   key_field: str = "id") -> List[Dict[str, Any]]:
        """
        去重数据
        
        Args:
            data: 数据列表
            key_field: 用于去重的字段名
            
        Returns:
            去重后的数据列表
        """
        seen = set()
        unique_data = []
        
        for item in data:
            key = item.get(key_field)
            if key and key not in seen:
                seen.add(key)
                unique_data.append(item)
            elif not key:
                # 如果没有key字段，使用内容hash
                content_hash = self._hash_content(item)
                if content_hash not in seen:
                    seen.add(content_hash)
                    unique_data.append(item)
        
        return unique_data
    
    def merge_datasets(self, file_paths: List[str], 
                      output_path: Optional[str] = None,
                      shuffle: bool = False) -> str:
        """
        合并多个数据集
        
        Args:
            file_paths: 文件路径列表
            output_path: 输出路径
            shuffle: 是否打乱顺序
            
        Returns:
            输出文件路径
        """
        all_data = []
        
        for file_path in file_paths:
            if file_path.endswith('.jsonl'):
                all_data.extend(self.load_qa_pairs(file_path))
            else:
                all_data.extend(self.load_design_proposals(file_path))
        
        # 去重
        all_data = self.deduplicate(all_data)
        
        # 打乱顺序
        if shuffle:
            import random
            random.shuffle(all_data)
        
        # 保存
        if output_path is None:
            output_path = self.output_dir / f"merged_dataset_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"
        
        self.save_qa_pairs(all_data, str(Path(output_path).name), "jsonl")
        
        return str(output_path)
    
    def _hash_content(self, item: Dict[str, Any]) -> str:
        """生成内容hash"""
        content_str = json.dumps(item, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(content_str.encode('utf-8')).hexdigest()
    
    def get_statistics(self, file_path: str) -> Dict[str, Any]:
        """
        获取数据集统计信息
        
        Args:
            file_path: 文件路径
            
        Returns:
            统计信息字典
        """
        # 先尝试作为JSON读取（因为raw格式保存的是JSON）
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # 确保data是列表
            if not isinstance(data, list):
                data = [data]
        except (json.JSONDecodeError, ValueError):
            # 如果JSON读取失败，尝试作为JSONL读取
            try:
                data = self.load_qa_pairs(file_path)
            except Exception:
                # 最后尝试作为设计方案读取
                data = self.load_design_proposals(file_path)
        
        stats = {
            'total_count': len(data),
            'file_size': os.path.getsize(file_path),
            'file_path': file_path
        }
        
        # 如果是问答对，统计问题类型
        if data and 'metadata' in data[0]:
            question_types = {}
            for item in data:
                q_type = item.get('metadata', {}).get('question_type', 'unknown')
                question_types[q_type] = question_types.get(q_type, 0) + 1
            stats['question_types'] = question_types
        
        return stats

