"""
微调格式转换器模块
将原始数据转换为大模型微调标准格式
"""

from typing import List, Dict, Any, Optional


class FineTuneFormatter:
    """微调格式转换器类"""
    
    SUPPORTED_FORMATS = ['alpaca', 'chatml', 'sharegpt', 'llama_factory']
    
    def __init__(self):
        """初始化格式转换器"""
        pass
    
    def format_qa_pairs(self, qa_pairs: List[Dict[str, Any]], 
                       format_type: str = 'alpaca') -> List[Dict[str, Any]]:
        """
        格式化问答对
        
        Args:
            qa_pairs: 原始问答对列表
            format_type: 格式类型
            
        Returns:
            格式化后的数据列表
        """
        if format_type == 'alpaca':
            return self._format_to_alpaca_qa(qa_pairs)
        elif format_type == 'chatml':
            return self._format_to_chatml_qa(qa_pairs)
        elif format_type == 'sharegpt':
            return self._format_to_sharegpt_qa(qa_pairs)
        elif format_type == 'llama_factory':
            return self._format_to_llama_factory_qa(qa_pairs)
        else:
            raise ValueError(f"不支持的格式类型: {format_type}")
    
    def format_design_proposals(self, proposals: List[Dict[str, Any]],
                               format_type: str = 'alpaca') -> List[Dict[str, Any]]:
        """
        格式化设计方案
        
        Args:
            proposals: 原始设计方案列表
            format_type: 格式类型
            
        Returns:
            格式化后的数据列表
        """
        if format_type == 'alpaca':
            return self._format_to_alpaca_design(proposals)
        elif format_type == 'chatml':
            return self._format_to_chatml_design(proposals)
        elif format_type == 'sharegpt':
            return self._format_to_sharegpt_design(proposals)
        elif format_type == 'llama_factory':
            return self._format_to_llama_factory_design(proposals)
        else:
            raise ValueError(f"不支持的格式类型: {format_type}")
    
    def _format_to_alpaca_qa(self, qa_pairs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换为Alpaca格式（问答对）"""
        formatted = []
        
        for qa in qa_pairs:
            # 构建instruction（包含代码上下文）
            code_context = qa.get('code_context', {})
            instruction_parts = ["基于以下代码库上下文回答问题。\n\n"]
            
            if code_context.get('files'):
                instruction_parts.append("代码库结构：\n")
                for file_path in code_context.get('files', [])[:5]:
                    instruction_parts.append(f"- {file_path}\n")
                instruction_parts.append("\n")
            
            # 添加代码片段
            if code_context.get('code_snippets'):
                instruction_parts.append("相关代码片段：\n")
                for file_path, snippet in list(code_context.get('code_snippets', {}).items())[:2]:
                    instruction_parts.append(f"```python\n# {file_path}\n{snippet[:500]}\n```\n")
            
            instruction = ''.join(instruction_parts).strip()
            
            formatted.append({
                'instruction': instruction or "基于代码库上下文回答问题。",
                'input': qa['question'],
                'output': qa['answer']
            })
        
        return formatted
    
    def _format_to_chatml_qa(self, qa_pairs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换为ChatML格式（问答对）"""
        formatted = []
        
        for qa in qa_pairs:
            code_context = qa.get('code_context', {})
            
            # 构建system消息
            system_parts = ["你是一个专业的代码库助手，能够基于代码库上下文回答问题。"]
            
            if code_context.get('files'):
                system_parts.append("\n\n以下是代码库的结构和相关信息：\n")
                system_parts.append(f"代码库：{code_context.get('repository', 'unknown')}\n")
                for file_path in code_context.get('files', [])[:5]:
                    system_parts.append(f"- {file_path}\n")
            
            formatted.append({
                'messages': [
                    {
                        'role': 'system',
                        'content': ''.join(system_parts)
                    },
                    {
                        'role': 'user',
                        'content': qa['question']
                    },
                    {
                        'role': 'assistant',
                        'content': qa['answer']
                    }
                ]
            })
        
        return formatted
    
    def _format_to_sharegpt_qa(self, qa_pairs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换为ShareGPT格式（问答对）"""
        formatted = []
        
        for qa in qa_pairs:
            code_context = qa.get('code_context', {})
            
            conversation = [
                {
                    'from': 'human',
                    'value': qa['question']
                },
                {
                    'from': 'gpt',
                    'value': qa['answer']
                }
            ]
            
            formatted.append({
                'conversations': conversation,
                'context': code_context
            })
        
        return formatted
    
    def _format_to_llama_factory_qa(self, qa_pairs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换为LLaMA-Factory格式（问答对）"""
        # LLaMA-Factory支持多种格式，这里使用alpaca格式
        return self._format_to_alpaca_qa(qa_pairs)
    
    def _format_to_alpaca_design(self, proposals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换为Alpaca格式（设计方案）"""
        formatted = []
        
        for proposal in proposals:
            repo_structure = proposal.get('repository_structure', {})
            design_proposal = proposal.get('design_proposal', {})
            
            # 构建instruction
            instruction_parts = ["基于以下代码库结构，设计一个新的架构方案。\n\n"]
            instruction_parts.append("当前代码库结构：\n")
            
            code_structure = repo_structure.get('code_structure', {})
            for module, files in list(code_structure.items())[:5]:
                instruction_parts.append(f"- {module}/: {len(files)}个文件\n")
            
            instruction = ''.join(instruction_parts).strip()
            
            # 构建input
            input_text = "请基于当前代码库结构，设计一个架构方案，并说明设计理由和实施步骤。"
            
            # 构建output
            output_parts = [f"## {design_proposal.get('architecture', 'Unknown')}架构设计方案\n\n"]
            output_parts.append(f"### 1. 架构概述\n{proposal.get('description', '')}\n\n")
            
            if design_proposal.get('services'):
                output_parts.append("### 2. 服务设计\n\n")
                for service in design_proposal['services']:
                    output_parts.append(f"**{service['name']}**\n")
                    output_parts.append(f"- 职责：{service.get('responsibility', '')}\n")
                    output_parts.append(f"- 文件：{', '.join(service.get('files', [])[:3])}\n\n")
            
            output_parts.append(f"### 3. 设计理由\n{design_proposal.get('rationale', '')}\n\n")
            
            solution = proposal.get('solution', {})
            if solution.get('steps'):
                output_parts.append("### 4. 实施步骤\n\n")
                for step in solution['steps']:
                    output_parts.append(f"{step['step']}. {step['action']}\n")
            
            output = ''.join(output_parts)
            
            formatted.append({
                'instruction': instruction,
                'input': input_text,
                'output': output
            })
        
        return formatted
    
    def _format_to_chatml_design(self, proposals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换为ChatML格式（设计方案）"""
        formatted = []
        
        for proposal in proposals:
            repo_structure = proposal.get('repository_structure', {})
            design_proposal = proposal.get('design_proposal', {})
            
            # 构建system消息
            system_parts = ["你是一个专业的软件架构师，能够基于代码库结构设计新的架构方案。"]
            system_parts.append("\n\n以下是代码库的结构：\n")
            
            code_structure = repo_structure.get('code_structure', {})
            for module in list(code_structure.keys())[:5]:
                system_parts.append(f"- {module}/: 模块\n")
            
            # 构建user消息
            user_content = "请基于当前代码库结构，设计一个架构方案，并说明设计理由和实施步骤。"
            
            # 构建assistant消息（简化版）
            assistant_parts = [f"## {design_proposal.get('architecture', 'Unknown')}架构设计方案\n\n"]
            assistant_parts.append(proposal.get('description', ''))
            
            formatted.append({
                'messages': [
                    {
                        'role': 'system',
                        'content': ''.join(system_parts)
                    },
                    {
                        'role': 'user',
                        'content': user_content
                    },
                    {
                        'role': 'assistant',
                        'content': ''.join(assistant_parts)
                    }
                ]
            })
        
        return formatted
    
    def _format_to_sharegpt_design(self, proposals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换为ShareGPT格式（设计方案）"""
        formatted = []
        
        for proposal in proposals:
            design_proposal = proposal.get('design_proposal', {})
            
            conversation = [
                {
                    'from': 'human',
                    'value': "请基于当前代码库结构，设计一个架构方案。"
                },
                {
                    'from': 'gpt',
                    'value': proposal.get('description', '')
                }
            ]
            
            formatted.append({
                'conversations': conversation,
                'context': proposal.get('repository_structure', {})
            })
        
        return formatted
    
    def _format_to_llama_factory_design(self, proposals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换为LLaMA-Factory格式（设计方案）"""
        return self._format_to_alpaca_design(proposals)

