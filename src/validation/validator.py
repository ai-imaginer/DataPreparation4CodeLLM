"""
数据验证框架模块
验证生成数据的质量
"""

import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple


class DataValidator:
    """数据验证器类"""
    
    def __init__(self, repo_path: Optional[str] = None):
        """
        初始化验证器
        
        Args:
            repo_path: 代码仓路径，用于验证代码路径
        """
        self.repo_path = Path(repo_path) if repo_path else None
    
    def validate_qa_pair(self, qa_pair: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证问答对
        
        Args:
            qa_pair: 问答对字典
            
        Returns:
            (是否有效, 错误列表)
        """
        errors = []
        
        # 检查必需字段
        if 'question' not in qa_pair:
            errors.append("缺少question字段")
        if 'answer' not in qa_pair:
            errors.append("缺少answer字段")
        
        # 检查问题不为空
        if qa_pair.get('question', '').strip() == '':
            errors.append("问题为空")
        
        # 检查答案不为空
        if qa_pair.get('answer', '').strip() == '':
            errors.append("答案为空")
        
        # 验证代码路径
        code_context = qa_pair.get('code_context', {})
        if self.repo_path and code_context.get('files'):
            for file_path in code_context.get('files', []):
                full_path = self.repo_path / file_path
                if not full_path.exists():
                    errors.append(f"代码路径不存在: {file_path}")
        
        # 检查元数据
        metadata = qa_pair.get('metadata', {})
        if not metadata:
            errors.append("缺少metadata字段")
        
        return len(errors) == 0, errors
    
    def validate_design_proposal(self, proposal: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证设计方案
        
        Args:
            proposal: 设计方案字典
            
        Returns:
            (是否有效, 错误列表)
        """
        errors = []
        
        # 检查必需字段
        if 'design_proposal' not in proposal:
            errors.append("缺少design_proposal字段")
        if 'solution' not in proposal:
            errors.append("缺少solution字段")
        
        # 验证设计方案结构
        design_proposal = proposal.get('design_proposal', {})
        if 'architecture' not in design_proposal:
            errors.append("设计方案缺少architecture字段")
        
        # 验证解决方案步骤
        solution = proposal.get('solution', {})
        if 'steps' not in solution:
            errors.append("解决方案缺少steps字段")
        elif not isinstance(solution['steps'], list):
            errors.append("steps必须是列表")
        elif len(solution['steps']) == 0:
            errors.append("steps不能为空")
        
        # 验证代码仓结构一致性
        repo_structure = proposal.get('repository_structure', {})
        if self.repo_path and repo_structure.get('modules'):
            modules = repo_structure['modules']
            for module in modules:
                module_path = self.repo_path / module
                if not module_path.exists():
                    errors.append(f"模块路径不存在: {module}")
        
        return len(errors) == 0, errors
    
    def validate_batch(self, data: List[Dict[str, Any]], 
                      data_type: str = 'qa') -> Dict[str, Any]:
        """
        批量验证数据
        
        Args:
            data: 数据列表
            data_type: 数据类型（'qa'或'design'）
            
        Returns:
            验证结果字典
        """
        results = {
            'total': len(data),
            'valid': 0,
            'invalid': 0,
            'errors': []
        }
        
        for i, item in enumerate(data):
            if data_type == 'qa':
                is_valid, errors = self.validate_qa_pair(item)
            elif data_type == 'design':
                is_valid, errors = self.validate_design_proposal(item)
            else:
                is_valid, errors = False, [f"未知的数据类型: {data_type}"]
            
            if is_valid:
                results['valid'] += 1
            else:
                results['invalid'] += 1
                results['errors'].append({
                    'index': i,
                    'id': item.get('id', f'item_{i}'),
                    'errors': errors
                })
        
        results['validity_rate'] = results['valid'] / results['total'] if results['total'] > 0 else 0
        
        return results
    
    def check_code_paths(self, file_paths: List[str]) -> Dict[str, bool]:
        """
        检查代码路径是否存在
        
        Args:
            file_paths: 文件路径列表
            
        Returns:
            路径存在性字典
        """
        results = {}
        
        if not self.repo_path:
            return results
        
        for file_path in file_paths:
            full_path = self.repo_path / file_path
            results[file_path] = full_path.exists()
        
        return results
    
    def calculate_quality_score(self, qa_pair: Dict[str, Any]) -> float:
        """
        计算问答对质量分数
        
        Args:
            qa_pair: 问答对字典
            
        Returns:
            质量分数（0-1）
        """
        score = 0.0
        
        # 问题长度（10%）
        question = qa_pair.get('question', '')
        if 10 <= len(question) <= 200:
            score += 0.1
        
        # 答案长度（20%）
        answer = qa_pair.get('answer', '')
        if 50 <= len(answer) <= 2000:
            score += 0.2
        elif len(answer) > 2000:
            score += 0.1  # 答案过长扣分
        
        # 代码上下文完整性（30%）
        code_context = qa_pair.get('code_context', {})
        if code_context.get('files'):
            score += 0.15
        if code_context.get('code_snippets'):
            score += 0.15
        
        # 元数据完整性（20%）
        metadata = qa_pair.get('metadata', {})
        if metadata.get('business_scenario'):
            score += 0.1
        if metadata.get('question_type'):
            score += 0.1
        
        # 答案相关性（20%）
        # 简单检查：答案中是否包含问题中的关键词
        question_lower = question.lower()
        answer_lower = answer.lower()
        keywords = [w for w in question_lower.split() if len(w) > 3]
        matched_keywords = sum(1 for kw in keywords if kw in answer_lower)
        if keywords:
            score += 0.2 * (matched_keywords / len(keywords))
        
        return min(score, 1.0)
    
    def filter_by_quality(self, data: List[Dict[str, Any]], 
                         min_score: float = 0.6,
                         data_type: str = 'qa') -> List[Dict[str, Any]]:
        """
        根据质量分数过滤数据
        
        Args:
            data: 数据列表
            min_score: 最小质量分数
            data_type: 数据类型
            
        Returns:
            过滤后的数据列表
        """
        filtered = []
        
        for item in data:
            if data_type == 'qa':
                score = self.calculate_quality_score(item)
            else:
                # 设计方案的质量评分简化处理
                score = 0.8 if self.validate_design_proposal(item)[0] else 0.3
            
            if score >= min_score:
                item['quality_score'] = score
                filtered.append(item)
        
        return filtered

