"""
主程序入口
命令行接口和主流程控制
"""

import argparse
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import get_config
from src.integration.github_client import GitHubClient
from src.core.repository_analyzer import RepositoryAnalyzer
from src.core.rule_extractor import BusinessRuleExtractor
from src.scenario1.qa_generator import QAGenerator
from src.scenario2.design_generator import DesignGenerator
from src.core.finetune_formatter import FineTuneFormatter
from src.core.data_manager import DataManager
from src.validation.validator import DataValidator


def scenario1_generate(repository: str, output: str, num_samples: int = 100,
                       format_type: str = 'raw', config_path: str = None):
    """场景1：生成问答对"""
    print(f"开始生成问答对...")
    print(f"代码仓: {repository}")
    print(f"输出: {output}")
    print(f"数量: {num_samples}")
    print(f"格式: {format_type}")
    
    # 加载配置
    config = get_config(config_path)
    
    # 初始化GitHub客户端
    github_client = GitHubClient(
        token=config.github_token,
        timeout=config.get('github.timeout', 30),
        max_retries=config.get('github.max_retries', 3)
    )
    
    # 处理代码仓（支持本地目录、zip文件、GitHub仓库）
    print("\n正在处理代码仓...")
    
    # 检查是否是本地目录
    if os.path.isdir(repository):
        print(f"检测到本地目录，直接使用: {repository}")
        local_repo_path = os.path.abspath(repository)
        need_cleanup = False
    else:
        need_cleanup = True
        # 检查是否是本地zip文件或zip URL
        is_zip = (os.path.isfile(repository) and repository.lower().endswith('.zip')) or \
                 (repository.startswith('http') and repository.endswith('.zip'))
        
        if is_zip:
            print("检测到zip文件，正在解压...")
            local_repo_path = github_client.clone_repository(repository, use_zip=True)
        else:
            print("正在从GitHub克隆代码仓...")
            local_repo_path = github_client.clone_repository(repository)
    
    print(f"代码仓已准备到: {local_repo_path}")
    
    try:
        # 分析代码仓
        print("\n正在分析代码仓...")
        repo_analyzer = RepositoryAnalyzer(
            repo_path=local_repo_path,
            ignore_patterns=config.get('code_analysis.ignore_patterns', []),
            max_file_size=config.get('code_analysis.max_file_size', 1048576)
        )
        analysis = repo_analyzer.analyze()
        print(f"分析完成: {analysis['statistics']['total_files']}个文件")
        
        # 提取业务规则
        print("\n正在提取业务规则...")
        rule_extractor = BusinessRuleExtractor(repo_analyzer)
        rules = rule_extractor.extract_rules()
        print(f"提取完成: {len(rules.get('domain_terms', {}))}个领域术语")
        
        # 生成问答对（num_samples作为上限）
        print(f"\n正在生成问答对（最多{num_samples}个）...")
        qa_generator = QAGenerator(repo_analyzer, rule_extractor, config)
        qa_pairs = qa_generator.generate(num_samples)
        print(f"生成完成: {len(qa_pairs)}个问答对（根据代码库实际情况生成）")
        
        # 验证数据
        print("\n正在验证数据...")
        validator = DataValidator(local_repo_path)
        validation_results = validator.validate_batch(qa_pairs, 'qa')
        print(f"验证结果: {validation_results['valid']}/{validation_results['total']}有效")
        
        # 过滤低质量数据
        if validation_results['invalid'] > 0:
            print("正在过滤低质量数据...")
            qa_pairs = validator.filter_by_quality(qa_pairs, min_score=0.6, data_type='qa')
            print(f"过滤后: {len(qa_pairs)}个问答对")
        
        # 格式化数据
        if format_type != 'raw':
            print(f"\n正在转换为{format_type}格式...")
            formatter = FineTuneFormatter()
            qa_pairs = formatter.format_qa_pairs(qa_pairs, format_type)
        
        # 保存数据
        print(f"\n正在保存数据到 {output}...")
        data_manager = DataManager(
            output_dir=config.output_dir,
            cache_dir=config.cache_dir
        )
        
        if format_type == 'raw' or format_type == 'json':
            saved_path = data_manager.save_qa_pairs(qa_pairs, output, 'json')
        else:
            saved_path = data_manager.save_qa_pairs(qa_pairs, output, 'jsonl')
        
        print(f"数据已保存到: {saved_path}")
        
        # 显示统计信息
        stats = data_manager.get_statistics(saved_path)
        print(f"\n统计信息:")
        print(f"  总数: {stats['total_count']}")
        print(f"  文件大小: {stats['file_size'] / 1024:.2f} KB")
        
    finally:
        # 清理临时代码仓（仅当需要时）
        if need_cleanup:
            print("\n正在清理临时文件...")
            github_client.cleanup_temp_repo(local_repo_path)
        else:
            print("\n使用本地目录，无需清理")


def scenario2_generate(repository: str, output: str, num_samples: int = 100,
                      architecture: str = None, format_type: str = 'raw', config_path: str = None):
    """场景2：生成设计方案"""
    print(f"开始生成设计方案...")
    print(f"代码仓: {repository}")
    print(f"输出: {output}")
    print(f"架构: {architecture or 'auto'}")
    print(f"格式: {format_type}")
    
    # 加载配置
    config = get_config(config_path)
    
    # 初始化GitHub客户端
    github_client = GitHubClient(
        token=config.github_token,
        timeout=config.get('github.timeout', 30),
        max_retries=config.get('github.max_retries', 3)
    )
    
    # 处理代码仓（支持本地目录、zip文件、GitHub仓库）
    print("\n正在处理代码仓...")
    
    # 检查是否是本地目录
    if os.path.isdir(repository):
        print(f"检测到本地目录，直接使用: {repository}")
        local_repo_path = os.path.abspath(repository)
        need_cleanup = False
    else:
        need_cleanup = True
        # 检查是否是本地zip文件或zip URL
        is_zip = (os.path.isfile(repository) and repository.lower().endswith('.zip')) or \
                 (repository.startswith('http') and repository.endswith('.zip'))
        
        if is_zip:
            print("检测到zip文件，正在解压...")
            local_repo_path = github_client.clone_repository(repository, use_zip=True)
        else:
            print("正在从GitHub克隆代码仓...")
            local_repo_path = github_client.clone_repository(repository)
    
    print(f"代码仓已准备到: {local_repo_path}")
    
    try:
        # 分析代码仓
        print("\n正在分析代码仓...")
        repo_analyzer = RepositoryAnalyzer(
            repo_path=local_repo_path,
            ignore_patterns=config.get('code_analysis.ignore_patterns', []),
            max_file_size=config.get('code_analysis.max_file_size', 1048576)
        )
        analysis = repo_analyzer.analyze()
        print(f"分析完成: {analysis['statistics']['total_modules']}个模块")
        
        # 生成设计方案（num_samples作为上限）
        print(f"\n正在生成设计方案（最多{num_samples}个）...")
        design_generator = DesignGenerator(repo_analyzer, config)
        proposals = design_generator.generate(architecture, num_proposals=num_samples)
        print(f"生成完成: {len(proposals)}个设计方案（根据代码库实际情况生成）")
        
        # 验证数据
        print("\n正在验证数据...")
        validator = DataValidator(local_repo_path)
        validation_results = validator.validate_batch(proposals, 'design')
        print(f"验证结果: {validation_results['valid']}/{validation_results['total']}有效")
        
        # 格式化数据
        if format_type != 'raw':
            print(f"\n正在转换为{format_type}格式...")
            formatter = FineTuneFormatter()
            proposals = formatter.format_design_proposals(proposals, format_type)
        
        # 保存数据
        print(f"\n正在保存数据到 {output}...")
        data_manager = DataManager(
            output_dir=config.output_dir,
            cache_dir=config.cache_dir
        )
        
        if format_type == 'raw' or format_type == 'json':
            saved_path = data_manager.save_design_proposals(proposals, output)
        else:
            # JSONL格式
            saved_path = data_manager.save_qa_pairs(proposals, output.replace('.json', '.jsonl'), 'jsonl')
        
        print(f"数据已保存到: {saved_path}")
        
    finally:
        # 清理临时代码仓（仅当需要时）
        if need_cleanup:
            print("\n正在清理临时文件...")
            github_client.cleanup_temp_repo(local_repo_path)
        else:
            print("\n使用本地目录，无需清理")


def format_data(input_file: str, output: str, format_type: str, scenario: str = 'qa'):
    """格式化数据"""
    print(f"正在格式化数据...")
    print(f"输入: {input_file}")
    print(f"输出: {output}")
    print(f"格式: {format_type}")
    print(f"场景: {scenario}")
    
    data_manager = DataManager()
    formatter = FineTuneFormatter()
    
    # 加载数据
    if scenario == 'qa':
        data = data_manager.load_qa_pairs(input_file)
        formatted = formatter.format_qa_pairs(data, format_type)
    else:
        data = data_manager.load_design_proposals(input_file)
        formatted = formatter.format_design_proposals(data, format_type)
    
    # 保存格式化后的数据
    if format_type in ['alpaca', 'chatml', 'sharegpt', 'llama_factory']:
        data_manager.save_qa_pairs(formatted, output, 'jsonl')
    else:
        data_manager.save_qa_pairs(formatted, output, 'json')
    
    print(f"格式化完成: {len(formatted)}条数据")


def merge_datasets(input_files: list, output: str, shuffle: bool = False):
    """合并数据集"""
    print(f"正在合并数据集...")
    print(f"输入文件: {', '.join(input_files)}")
    print(f"输出: {output}")
    
    data_manager = DataManager()
    merged_path = data_manager.merge_datasets(input_files, output, shuffle)
    
    stats = data_manager.get_statistics(merged_path)
    print(f"合并完成: {stats['total_count']}条数据")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='本地代码仓的智能训练数据生成与处理系统'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='命令')
    
    # 场景1：生成问答对
    parser_scenario1 = subparsers.add_parser('scenario1', help='场景1：生成问答对')
    parser_scenario1.add_argument('--repository', required=True, 
                                  help='代码仓路径：GitHub仓库（owner/repo）、本地目录路径、本地zip文件路径或zip URL')
    parser_scenario1.add_argument('--output', required=True, help='输出文件路径')
    parser_scenario1.add_argument('--num-samples', type=int, default=100, help='生成数量')
    parser_scenario1.add_argument('--format', default='raw', 
                                 choices=['raw', 'alpaca', 'chatml', 'sharegpt', 'llama_factory'],
                                 help='输出格式')
    parser_scenario1.add_argument('--config', help='配置文件路径')
    
    # 场景2：生成设计方案
    parser_scenario2 = subparsers.add_parser('scenario2', help='场景2：生成设计方案')
    parser_scenario2.add_argument('--repository', required=True,
                                  help='代码仓路径：GitHub仓库（owner/repo）、本地目录路径、本地zip文件路径或zip URL')
    parser_scenario2.add_argument('--output', required=True, help='输出文件路径')
    parser_scenario2.add_argument('--num-samples', type=int, default=100, help='生成数量')
    parser_scenario2.add_argument('--architecture', 
                                  choices=['microservices', 'monolithic', 'layered'],
                                  help='架构模式')
    parser_scenario2.add_argument('--format', default='raw',
                                 choices=['raw', 'alpaca', 'chatml', 'sharegpt', 'llama_factory'],
                                 help='输出格式')
    parser_scenario2.add_argument('--config', help='配置文件路径')
    
    # 格式化数据
    parser_format = subparsers.add_parser('format', help='格式化数据')
    parser_format.add_argument('--input', required=True, help='输入文件路径')
    parser_format.add_argument('--output', required=True, help='输出文件路径')
    parser_format.add_argument('--format', required=True,
                              choices=['alpaca', 'chatml', 'sharegpt', 'llama_factory'],
                              help='目标格式')
    parser_format.add_argument('--scenario', default='qa',
                              choices=['qa', 'design'],
                              help='数据类型')
    
    # 合并数据集
    parser_merge = subparsers.add_parser('merge', help='合并数据集')
    parser_merge.add_argument('--input', nargs='+', required=True, help='输入文件列表')
    parser_merge.add_argument('--output', required=True, help='输出文件路径')
    parser_merge.add_argument('--shuffle', action='store_true', help='打乱顺序')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'scenario1':
            scenario1_generate(
                repository=args.repository,
                output=args.output,
                num_samples=args.num_samples,
                format_type=args.format,
                config_path=args.config
            )
        elif args.command == 'scenario2':
            scenario2_generate(
                repository=args.repository,
                output=args.output,
                num_samples=args.num_samples,
                architecture=args.architecture,
                format_type=args.format,
                config_path=args.config
            )
        elif args.command == 'format':
            format_data(
                input_file=args.input,
                output=args.output,
                format_type=args.format,
                scenario=args.scenario
            )
        elif args.command == 'merge':
            merge_datasets(
                input_files=args.input,
                output=args.output,
                shuffle=args.shuffle
            )
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

