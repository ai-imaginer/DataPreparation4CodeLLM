"""
场景1：问答对生成器模块
基于业务规则生成问答对
"""

import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path


class QAGenerator:
    """问答对生成器类"""
    
    def __init__(self, repo_analyzer, rule_extractor, config=None):
        """
        初始化问答对生成器
        
        Args:
            repo_analyzer: RepositoryAnalyzer实例
            rule_extractor: BusinessRuleExtractor实例
            config: 配置对象
        """
        self.repo_analyzer = repo_analyzer
        self.rule_extractor = rule_extractor
        self.config = config
        
        # 获取分析结果
        self.analysis = repo_analyzer.analyze()
        self.rules = rule_extractor.extract_rules()
    
    def generate(self, num_samples: int = 100) -> List[Dict[str, Any]]:
        """
        生成问答对
        
        Args:
            num_samples: 最大生成数量（上限），根据代码库实际情况生成，最多不超过此值
            
        Returns:
            问答对列表
        """
        qa_pairs = []
        
        # 生成不同类型的问答对
        question_types = self.config.get('scenario1.question_types', []) if self.config else [
            'code_search', 'function_understanding', 'implementation_details', 'best_practices'
        ]
        
        # 先尝试生成尽可能多的数据，不限制数量
        for q_type in question_types:
            # 传入一个较大的数字作为上限，让方法根据实际情况生成
            type_qa_pairs = self._generate_by_type(q_type, num_samples)
            qa_pairs.extend(type_qa_pairs)
        
        # 如果数量不足num_samples，尝试补充生成
        if len(qa_pairs) < num_samples:
            remaining = num_samples - len(qa_pairs)
            additional_pairs = self._generate_by_type('code_search', remaining)
            qa_pairs.extend(additional_pairs)
        
        # 如果生成的数据超过num_samples，截断到num_samples
        return qa_pairs[:num_samples]
    
    def _generate_by_type(self, question_type: str, max_num: int) -> List[Dict[str, Any]]:
        """
        按类型生成问答对
        
        Args:
            question_type: 问题类型
            max_num: 最大生成数量（上限），根据实际情况生成，最多不超过此值
            
        Returns:
            问答对列表
        """
        qa_pairs = []
        
        if question_type == 'code_search':
            qa_pairs = self._generate_code_search_qa(max_num)
        elif question_type == 'function_understanding':
            qa_pairs = self._generate_function_understanding_qa(max_num)
        elif question_type == 'implementation_details':
            qa_pairs = self._generate_implementation_details_qa(max_num)
        elif question_type == 'best_practices':
            qa_pairs = self._generate_best_practices_qa(max_num)
        
        return qa_pairs
    
    def _generate_code_search_qa(self, max_num: int) -> List[Dict[str, Any]]:
        """
        生成代码搜索类问答对
        
        Args:
            max_num: 最大生成数量（上限），根据实际情况生成，最多不超过此值
            
        Returns:
            问答对列表
        """
        qa_pairs = []
        
        # 从领域术语生成（根据实际有多少术语生成多少）
        domain_terms = self.rules.get('domain_terms', {})
        available_terms = [(term, locations) for term, locations in domain_terms.items() if locations]
        
        # 生成数量不超过max_num和实际可用术语数
        terms_to_generate = min(len(available_terms), max_num)
        for term, locations in available_terms[:terms_to_generate]:
            location = locations[0]
            question = f"如何在代码仓中查找{term}相关的功能？"
            
            # 构建答案
            answer_parts = [f"{term}相关的功能位于以下位置：\n\n"]
            
            for loc in locations[:5]:  # 限制显示数量
                answer_parts.append(f"- **{loc['name']}** ({loc['type']})")
                answer_parts.append(f"  - 文件: {loc['file']}\n")
            
            answer = ''.join(answer_parts)
            
            # 获取代码上下文
            code_context = self._get_code_context(locations[0]['file'])
            
            qa_pair = self._create_qa_pair(
                question=question,
                answer=answer,
                question_type='code_search',
                code_context=code_context,
                business_scenario=term
            )
            qa_pairs.append(qa_pair)
        
        # 如果还有空间，从模块结构生成
        remaining = max_num - len(qa_pairs)
        if remaining > 0:
            modules = self.analysis['structure'].get('modules', [])
            modules_to_generate = min(len(modules), remaining)
            for module in modules[:modules_to_generate]:
                question = f"如何找到{module}模块的代码？"
                
                module_files = [f for f in self.analysis['structure'].get('files', []) 
                              if f.startswith(module)]
                
                answer = f"{module}模块的代码位于以下文件：\n\n"
                for file_path in module_files[:10]:
                    answer += f"- {file_path}\n"
                
                code_context = {'module': module, 'files': module_files[:5]}
                
                qa_pair = self._create_qa_pair(
                    question=question,
                    answer=answer,
                    question_type='code_search',
                    code_context=code_context,
                    business_scenario=module
                )
                qa_pairs.append(qa_pair)
        
        return qa_pairs
    
    def _generate_function_understanding_qa(self, max_num: int) -> List[Dict[str, Any]]:
        """
        生成功能理解类问答对
        
        Args:
            max_num: 最大生成数量（上限），根据实际情况生成，最多不超过此值
            
        Returns:
            问答对列表
        """
        qa_pairs = []
        
        metadata = self.analysis['metadata']
        all_functions = list(metadata.get('functions', {}).values())
        
        # 根据实际函数数量和max_num生成
        functions_to_generate = min(len(all_functions), max_num)
        functions = all_functions[:functions_to_generate]
        
        for func_info in functions:
            func_name = func_info['name']
            question = f"{func_name}函数的功能是什么？它是如何实现的？"
            
            # 构建答案
            answer = f"**{func_name}函数**\n\n"
            answer += f"- 文件位置: {func_info['file']}\n"
            answer += f"- 参数: {', '.join(func_info.get('parameters', []))}\n"
            answer += f"- 行号: {func_info.get('line', 'N/A')}\n\n"
            answer += "该函数的具体实现请查看源代码文件。"
            
            code_context = self._get_code_context(func_info['file'], func_name)
            
            qa_pair = self._create_qa_pair(
                question=question,
                answer=answer,
                question_type='function_understanding',
                code_context=code_context,
                business_scenario=self._extract_scenario_from_file(func_info['file'])
            )
            qa_pairs.append(qa_pair)
        
        return qa_pairs
    
    def _generate_implementation_details_qa(self, max_num: int) -> List[Dict[str, Any]]:
        """
        生成实现细节类问答对
        
        Args:
            max_num: 最大生成数量（上限），根据实际情况生成，最多不超过此值
            
        Returns:
            问答对列表
        """
        qa_pairs = []
        
        metadata = self.analysis['metadata']
        all_classes = list(metadata.get('classes', {}).values())
        
        # 根据实际类数量和max_num生成
        classes_to_generate = min(len(all_classes), max_num)
        classes = all_classes[:classes_to_generate]
        
        for class_info in classes:
            class_name = class_info['name']
            question = f"{class_name}类的主要方法有哪些？"
            
            methods = class_info.get('methods', [])
            answer = f"**{class_name}类**的主要方法包括：\n\n"
            
            for method in methods:
                answer += f"- {method}\n"
            
            answer += f"\n该类定义在文件: {class_info['file']}"
            
            code_context = self._get_code_context(class_info['file'], class_name)
            
            qa_pair = self._create_qa_pair(
                question=question,
                answer=answer,
                question_type='implementation_details',
                code_context=code_context,
                business_scenario=self._extract_scenario_from_file(class_info['file'])
            )
            qa_pairs.append(qa_pair)
        
        return qa_pairs
    
    def _generate_best_practices_qa(self, max_num: int) -> List[Dict[str, Any]]:
        """
        生成最佳实践类问答对
        
        Args:
            max_num: 最大生成数量（上限），根据实际情况生成，最多不超过此值
            
        Returns:
            问答对列表
        """
        qa_pairs = []
        
        # 从命名模式生成
        naming_patterns = self.rules.get('naming_patterns', {})
        
        # 生成关于命名规范的问答
        if naming_patterns.get('class_prefixes') and len(qa_pairs) < max_num:
            question = "代码仓中类的命名规范是什么？"
            
            prefixes = list(naming_patterns['class_prefixes'].keys())[:5]
            answer = "根据代码分析，类的命名规范如下：\n\n"
            for prefix in prefixes:
                count = naming_patterns['class_prefixes'][prefix]
                answer += f"- 以'{prefix}'开头的类有{count}个\n"
            
            qa_pair = self._create_qa_pair(
                question=question,
                answer=answer,
                question_type='best_practices',
                code_context={},
                business_scenario='naming_convention'
            )
            qa_pairs.append(qa_pair)
        
        # 从API模式生成
        api_patterns = self.rules.get('api_patterns', [])
        remaining = max_num - len(qa_pairs)
        if remaining > 0:
            api_patterns_to_generate = min(len(api_patterns), remaining)
            for api_pattern in api_patterns[:api_patterns_to_generate]:
                question = f"如何调用{api_pattern['name']}这个API？"
                
                answer = f"**{api_pattern['name']}**是一个API函数。\n\n"
                answer += f"- 文件位置: {api_pattern['file']}\n"
                answer += f"- 类型: {api_pattern['type']}\n"
                answer += "\n具体调用方式请参考源代码实现。"
                
                code_context = self._get_code_context(api_pattern['file'])
                
                qa_pair = self._create_qa_pair(
                    question=question,
                    answer=answer,
                    question_type='best_practices',
                    code_context=code_context,
                    business_scenario='api_usage'
                )
                qa_pairs.append(qa_pair)
        
        return qa_pairs
    
    def _create_qa_pair(self, question: str, answer: str, question_type: str,
                       code_context: Dict[str, Any], business_scenario: str) -> Dict[str, Any]:
        """创建问答对"""
        return {
            'id': f"qa_{uuid.uuid4().hex[:8]}",
            'question': question,
            'answer': answer,
            'code_context': code_context,
            'metadata': {
                'business_scenario': business_scenario,
                'question_type': question_type,
                'difficulty': self._estimate_difficulty(question, answer),
                'language': self._detect_language(code_context),
                'generated_at': datetime.now().isoformat()
            },
            'trace': {
                'generation_method': 'rule_based',
                'confidence': 0.8
            }
        }
    
    def _get_code_context(self, file_path: str, symbol: Optional[str] = None) -> Dict[str, Any]:
        """获取代码上下文"""
        context = {
            'repository': str(self.repo_analyzer.repo_path),
            'files': [file_path]
        }
        
        # 尝试读取代码片段
        full_path = Path(self.repo_analyzer.repo_path) / file_path
        if full_path.exists():
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 限制代码片段长度
                    context['code_snippets'] = {
                        file_path: content[:1000]  # 限制1000字符
                    }
            except Exception:
                pass
        
        return context
    
    def _extract_scenario_from_file(self, file_path: str) -> str:
        """从文件路径提取业务场景"""
        parts = file_path.split('/')
        if len(parts) > 1:
            return parts[0]
        return 'general'
    
    def _estimate_difficulty(self, question: str, answer: str) -> str:
        """估算难度"""
        if len(answer) > 500:
            return 'hard'
        elif len(answer) > 200:
            return 'medium'
        else:
            return 'easy'
    
    def _detect_language(self, code_context: Dict[str, Any]) -> str:
        """检测编程语言"""
        files = code_context.get('files', [])
        if files:
            ext = Path(files[0]).suffix.lower()
            lang_map = {
                '.py': 'python',
                '.java': 'java',
                '.js': 'javascript',
                '.ts': 'typescript',
                '.go': 'go'
            }
            return lang_map.get(ext, 'unknown')
        return 'unknown'

