"""
场景2：设计方案生成器模块
基于代码仓结构生成设计方案
"""

import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional


class DesignGenerator:
    """设计方案生成器类"""
    
    def __init__(self, repo_analyzer, config=None):
        """
        初始化设计方案生成器
        
        Args:
            repo_analyzer: RepositoryAnalyzer实例
            config: 配置对象
        """
        self.repo_analyzer = repo_analyzer
        self.config = config
        
        # 获取分析结果
        self.analysis = repo_analyzer.analyze()
    
    def generate(self, architecture: Optional[str] = None, 
                num_proposals: int = 1) -> List[Dict[str, Any]]:
        """
        生成设计方案
        
        Args:
            architecture: 架构模式（microservices, monolithic等）
            num_proposals: 最大生成数量（上限），根据代码库实际情况生成，最多不超过此值
            
        Returns:
            设计方案列表
        """
        proposals = []
        
        # 可用的架构模式列表
        available_architectures = ['microservices', 'monolithic', 'layered']
        
        # 根据代码库结构确定可以生成多少个不同的方案
        structure = self.analysis['structure']
        modules = structure.get('modules', [])
        
        # 如果代码库很小（模块数少于2），最多生成1个方案
        if len(modules) < 2:
            max_meaningful_proposals = 1
        # 如果代码库中等（模块数2-5），最多生成3个方案（每种架构一个）
        elif len(modules) < 6:
            max_meaningful_proposals = min(3, len(available_architectures))
        # 如果代码库较大，可以生成更多方案
        else:
            max_meaningful_proposals = min(num_proposals, len(available_architectures) * 3)  # 每种架构最多3个变体
        
        # 实际生成数量不超过max_meaningful_proposals和num_proposals
        actual_num_proposals = min(max_meaningful_proposals, num_proposals)
        
        if architecture is None:
            # 如果未指定架构，生成不同的架构
            # 自动选择架构模式作为第一个
            base_architecture = self._suggest_architecture()
            # 为每个提案选择不同的架构（循环使用）
            architectures = []
            for i in range(actual_num_proposals):
                arch_idx = (available_architectures.index(base_architecture) + i) % len(available_architectures)
                architectures.append(available_architectures[arch_idx])
        else:
            # 如果指定了架构，生成该架构的不同变体
            architectures = [architecture] * actual_num_proposals
        
        for i, arch in enumerate(architectures):
            proposal = self._generate_design_proposal(arch, variant_index=i % 3)  # 最多3个变体
            proposals.append(proposal)
        
        return proposals
    
    def _generate_design_proposal(self, architecture: str, variant_index: int = 0) -> Dict[str, Any]:
        """
        生成单个设计方案
        
        Args:
            architecture: 架构模式
            variant_index: 变体索引，用于生成不同的设计方案变体
        """
        structure = self.analysis['structure']
        modules = structure.get('modules', [])
        
        if architecture == 'microservices':
            return self._generate_microservices_design(modules, structure, variant_index)
        elif architecture == 'monolithic':
            return self._generate_monolithic_design(modules, structure, variant_index)
        elif architecture == 'layered':
            return self._generate_layered_design(modules, structure, variant_index)
        else:
            return self._generate_generic_design(modules, structure, architecture, variant_index)
    
    def _generate_microservices_design(self, modules: List[str], 
                                     structure: Dict[str, Any],
                                     variant_index: int = 0) -> Dict[str, Any]:
        """生成微服务架构设计方案"""
        services = []
        
        # 基于模块拆分服务，根据variant_index调整拆分策略
        if variant_index == 0:
            # 策略1：按模块拆分
            for module in modules:
                module_files = [f for f in structure.get('files', []) 
                              if f.startswith(module)]
                
                service = {
                    'name': f"{module}-service",
                    'responsibility': f"处理{module}相关的业务逻辑",
                    'files': module_files,
                    'interfaces': self._identify_interfaces(module_files),
                    'dependencies': self._identify_dependencies(module_files)
                }
                services.append(service)
        elif variant_index == 1 and len(modules) > 2:
            # 策略2：合并相关模块
            # 将前两个模块合并为一个服务
            merged_files = []
            for module in modules[:2]:
                module_files = [f for f in structure.get('files', []) 
                              if f.startswith(module)]
                merged_files.extend(module_files)
            
            services.append({
                'name': f"{'-'.join(modules[:2])}-service",
                'responsibility': f"处理{modules[0]}和{modules[1]}相关的业务逻辑",
                'files': merged_files,
                'interfaces': self._identify_interfaces(merged_files),
                'dependencies': self._identify_dependencies(merged_files)
            })
            
            # 其他模块单独成服务
            for module in modules[2:]:
                module_files = [f for f in structure.get('files', []) 
                              if f.startswith(module)]
                services.append({
                    'name': f"{module}-service",
                    'responsibility': f"处理{module}相关的业务逻辑",
                    'files': module_files,
                    'interfaces': self._identify_interfaces(module_files),
                    'dependencies': self._identify_dependencies(module_files)
                })
        else:
            # 策略3：细粒度拆分（如果有子目录）
            for module in modules:
                module_files = [f for f in structure.get('files', []) 
                              if f.startswith(module)]
                # 进一步按文件类型拆分
                if len(module_files) > 5:
                    # 拆分为多个小服务
                    chunk_size = max(1, len(module_files) // 2)
                    for i in range(0, len(module_files), chunk_size):
                        chunk_files = module_files[i:i+chunk_size]
                        services.append({
                            'name': f"{module}-service-{i//chunk_size + 1}",
                            'responsibility': f"处理{module}模块的部分功能",
                            'files': chunk_files,
                            'interfaces': self._identify_interfaces(chunk_files),
                            'dependencies': self._identify_dependencies(chunk_files)
                        })
                else:
                    services.append({
                        'name': f"{module}-service",
                        'responsibility': f"处理{module}相关的业务逻辑",
                        'files': module_files,
                        'interfaces': self._identify_interfaces(module_files),
                        'dependencies': self._identify_dependencies(module_files)
                    })
        
        # 生成设计方案
        design_proposal = {
            'architecture': 'microservices',
            'services': services,
            'design_patterns': ['API Gateway', 'Service Discovery'],
            'rationale': f"基于代码库的{len(modules)}个模块，建议拆分为{len(services)}个微服务。每个服务对应一个业务模块，保持清晰的边界。"
        }
        
        # 生成解决方案
        solution = self._generate_solution(design_proposal, 'microservices')
        
        # 生成trace
        trace = self._generate_trace('microservices', modules, services)
        
        # 根据variant_index生成不同的title
        if variant_index == 0:
            title = f"基于代码仓结构的微服务架构设计方案（{len(services)}个服务）"
        elif variant_index == 1:
            title = f"微服务架构设计方案 - 模块合并策略（{len(services)}个服务）"
        else:
            title = f"微服务架构设计方案 - 细粒度拆分策略（{len(services)}个服务）"
        
        return {
            'id': f"design_{uuid.uuid4().hex[:8]}",
            'title': title,
            'description': f"针对当前代码仓结构，提出微服务拆分方案，包含{len(services)}个服务。",
            'repository_structure': {
                'root': str(self.repo_analyzer.repo_path),
                'modules': modules,
                'dependencies': self.analysis['metadata'].get('dependencies', []),
                'entry_points': structure.get('entry_points', []),
                'code_structure': self._get_code_structure(modules, structure)
            },
            'design_proposal': design_proposal,
            'solution': solution,
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'confidence': 0.85,
                'complexity': 'high'
            },
            'trace': trace
        }
    
    def _generate_monolithic_design(self, modules: List[str],
                                   structure: Dict[str, Any],
                                   variant_index: int = 0) -> Dict[str, Any]:
        """生成单体架构设计方案"""
        # 根据variant_index选择不同的分层策略
        if variant_index == 0:
            layers = ['presentation', 'business', 'data']
            patterns = ['MVC', 'Repository Pattern']
            rationale = '当前代码库适合采用单体架构，通过三层架构组织代码。'
        elif variant_index == 1:
            layers = ['api', 'service', 'repository', 'model']
            patterns = ['Layered Architecture', 'Dependency Injection']
            rationale = '采用四层架构，将API、服务、仓储和模型分离。'
        else:
            layers = ['controller', 'service', 'dao', 'entity']
            patterns = ['MVC', 'Service Layer', 'DAO Pattern']
            rationale = '采用经典MVC架构，包含控制器、服务、数据访问和实体层。'
        
        design_proposal = {
            'architecture': 'monolithic',
            'layers': layers,
            'modules': modules,
            'design_patterns': patterns,
            'rationale': rationale
        }
        
        solution = self._generate_solution(design_proposal, 'monolithic')
        trace = self._generate_trace('monolithic', modules, [])
        
        # 根据variant_index生成不同的title
        if variant_index == 0:
            title = f'基于代码仓结构的单体架构设计方案（三层架构，{len(modules)}个模块）'
        elif variant_index == 1:
            title = f'单体架构设计方案 - 四层架构（{len(modules)}个模块）'
        else:
            title = f'单体架构设计方案 - MVC模式（{len(modules)}个模块）'
        
        return {
            'id': f"design_{uuid.uuid4().hex[:8]}",
            'title': title,
            'description': f'针对当前代码仓结构，提出单体架构设计方案，包含{len(layers)}个层次。',
            'repository_structure': {
                'root': str(self.repo_analyzer.repo_path),
                'modules': modules
            },
            'design_proposal': design_proposal,
            'solution': solution,
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'confidence': 0.80,
                'complexity': 'medium'
            },
            'trace': trace
        }
    
    def _generate_layered_design(self, modules: List[str],
                               structure: Dict[str, Any],
                               variant_index: int = 0) -> Dict[str, Any]:
        """生成分层架构设计方案"""
        # 根据variant_index选择不同的分层策略
        if variant_index == 0:
            layers = {
                'presentation': [],
                'business': [],
                'data': []
            }
            # 根据文件路径分配到不同层
            for file_path in structure.get('files', []):
                if any(keyword in file_path.lower() for keyword in ['api', 'controller', 'route']):
                    layers['presentation'].append(file_path)
                elif any(keyword in file_path.lower() for keyword in ['model', 'entity', 'dao']):
                    layers['data'].append(file_path)
                else:
                    layers['business'].append(file_path)
            patterns = ['Layered Architecture', 'Dependency Injection']
            rationale = '采用三层架构，将代码组织为表示层、业务层和数据层。'
        elif variant_index == 1:
            layers = {
                'api': [],
                'service': [],
                'repository': [],
                'model': []
            }
            for file_path in structure.get('files', []):
                if any(keyword in file_path.lower() for keyword in ['api', 'controller', 'route', 'endpoint']):
                    layers['api'].append(file_path)
                elif any(keyword in file_path.lower() for keyword in ['service', 'handler', 'manager']):
                    layers['service'].append(file_path)
                elif any(keyword in file_path.lower() for keyword in ['repository', 'dao', 'data']):
                    layers['repository'].append(file_path)
                else:
                    layers['model'].append(file_path)
            patterns = ['Clean Architecture', 'Dependency Inversion']
            rationale = '采用四层架构，遵循清洁架构原则，实现依赖倒置。'
        else:
            layers = {
                'controller': [],
                'service': [],
                'dao': [],
                'entity': []
            }
            for file_path in structure.get('files', []):
                if any(keyword in file_path.lower() for keyword in ['controller', 'ctrl']):
                    layers['controller'].append(file_path)
                elif any(keyword in file_path.lower() for keyword in ['service', 'svc']):
                    layers['service'].append(file_path)
                elif any(keyword in file_path.lower() for keyword in ['dao', 'repository', 'repo']):
                    layers['dao'].append(file_path)
                else:
                    layers['entity'].append(file_path)
            patterns = ['MVC', 'Service Layer', 'Repository Pattern']
            rationale = '采用经典分层架构，包含控制器、服务、数据访问和实体层。'
        
        design_proposal = {
            'architecture': 'layered',
            'layers': layers,
            'design_patterns': patterns,
            'rationale': rationale
        }
        
        solution = self._generate_solution(design_proposal, 'layered')
        trace = self._generate_trace('layered', modules, [])
        
        # 根据variant_index生成不同的title
        layer_count = len(layers)
        if variant_index == 0:
            title = f'基于代码仓结构的分层架构设计方案（三层架构，{len(modules)}个模块）'
        elif variant_index == 1:
            title = f'分层架构设计方案 - 清洁架构（{layer_count}层，{len(modules)}个模块）'
        else:
            title = f'分层架构设计方案 - 经典MVC（{layer_count}层，{len(modules)}个模块）'
        
        return {
            'id': f"design_{uuid.uuid4().hex[:8]}",
            'title': title,
            'description': f'针对当前代码仓结构，提出分层架构设计方案，包含{layer_count}个层次。',
            'repository_structure': {
                'root': str(self.repo_analyzer.repo_path),
                'modules': modules
            },
            'design_proposal': design_proposal,
            'solution': solution,
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'confidence': 0.75,
                'complexity': 'medium'
            },
            'trace': trace
        }
    
    def _generate_generic_design(self, modules: List[str],
                                structure: Dict[str, Any],
                                architecture: str,
                                variant_index: int = 0) -> Dict[str, Any]:
        """生成通用设计方案"""
        design_proposal = {
            'architecture': architecture,
            'modules': modules,
            'rationale': f'基于代码库结构，采用{architecture}架构模式。'
        }
        
        solution = self._generate_solution(design_proposal, architecture)
        trace = self._generate_trace(architecture, modules, [])
        
        # 根据variant_index生成不同的title
        if variant_index > 0:
            title = f'基于代码仓结构的{architecture}架构设计方案 - 变体{variant_index + 1}（{len(modules)}个模块）'
        else:
            title = f'基于代码仓结构的{architecture}架构设计方案（{len(modules)}个模块）'
        
        return {
            'id': f"design_{uuid.uuid4().hex[:8]}",
            'title': title,
            'description': f'针对当前代码仓结构，提出{architecture}架构设计方案。',
            'repository_structure': {
                'root': str(self.repo_analyzer.repo_path),
                'modules': modules
            },
            'design_proposal': design_proposal,
            'solution': solution,
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'confidence': 0.70,
                'complexity': 'medium'
            },
            'trace': trace
        }
    
    def _generate_solution(self, design_proposal: Dict[str, Any],
                          architecture: str) -> Dict[str, Any]:
        """生成解决方案"""
        steps = []
        
        if architecture == 'microservices':
            services = design_proposal.get('services', [])
            for i, service in enumerate(services, 1):
                steps.append({
                    'step': i,
                    'action': f"创建独立的{service['name']}项目",
                    'files_affected': service.get('files', [])[:5],
                    'code_changes': f"将{service['name']}相关的代码迁移到新项目"
                })
            
            steps.append({
                'step': len(services) + 1,
                'action': '实现API Gateway统一入口',
                'files_affected': [],
                'code_changes': '创建API Gateway服务，统一管理所有服务的路由'
            })
        else:
            steps.append({
                'step': 1,
                'action': '重构代码结构',
                'files_affected': [],
                'code_changes': '按照设计方案重新组织代码结构'
            })
        
        implementation_trace = [
            {
                'timestamp': datetime.now().isoformat(),
                'action': 'analyze_structure',
                'result': f"identified_{len(design_proposal.get('modules', []))}_modules"
            },
            {
                'timestamp': datetime.now().isoformat(),
                'action': 'generate_design',
                'result': f"created_{architecture}_design"
            }
        ]
        
        return {
            'steps': steps,
            'implementation_trace': implementation_trace
        }
    
    def _generate_trace(self, architecture: str, modules: List[str],
                       services: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """生成设计决策trace"""
        trace = [
            {
                'timestamp': datetime.now().isoformat(),
                'action': 'analyze_repository_structure',
                'result': {
                    'modules_count': len(modules),
                    'modules': modules
                }
            },
            {
                'timestamp': datetime.now().isoformat(),
                'action': 'select_architecture',
                'result': {
                    'architecture': architecture,
                    'reason': f'基于{len(modules)}个模块的结构选择{architecture}架构'
                }
            }
        ]
        
        if services:
            trace.append({
                'timestamp': datetime.now().isoformat(),
                'action': 'design_services',
                'result': {
                    'services_count': len(services),
                    'services': [s['name'] for s in services]
                }
            })
        
        return trace
    
    def _suggest_architecture(self) -> str:
        """建议架构模式"""
        modules = self.analysis['structure'].get('modules', [])
        
        if len(modules) >= 3:
            return 'microservices'
        elif len(modules) >= 2:
            return 'layered'
        else:
            return 'monolithic'
    
    def _identify_interfaces(self, files: List[str]) -> List[str]:
        """识别接口"""
        interfaces = []
        
        metadata = self.analysis['metadata']
        for file_path in files[:10]:  # 限制处理数量
            # 查找该文件中的类和函数
            for key, func_info in metadata.get('functions', {}).items():
                if func_info['file'] == file_path:
                    if 'api' in func_info['name'].lower() or 'endpoint' in func_info['name'].lower():
                        interfaces.append(func_info['name'])
        
        return interfaces[:5]  # 限制返回数量
    
    def _identify_dependencies(self, files: List[str]) -> List[str]:
        """识别依赖"""
        dependencies = set()
        
        metadata = self.analysis['metadata']
        for file_path in files[:10]:
            imports = metadata.get('imports', {}).get(file_path, [])
            for imp in imports:
                dep = imp.split('.')[0]
                dependencies.add(dep)
        
        return list(dependencies)[:10]
    
    def _get_code_structure(self, modules: List[str],
                           structure: Dict[str, Any]) -> Dict[str, List[str]]:
        """获取代码结构"""
        code_structure = {}
        
        for module in modules:
            module_files = [f for f in structure.get('files', []) 
                          if f.startswith(module)]
            code_structure[module] = module_files[:10]  # 限制文件数量
        
        return code_structure

