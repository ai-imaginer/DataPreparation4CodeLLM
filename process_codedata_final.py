"""
处理codedata目录下的所有代码库（ZIP文件和目录）
同时执行scenario1和scenario2，并合并结果
"""
import os
import subprocess
import sys
import json

def process_repository(repo_path, output_dir, num_samples=10000):
    """处理单个代码库，同时执行scenario1和scenario2，并合并结果"""
    if os.path.isfile(repo_path):
        repo_name = os.path.basename(repo_path).replace('.zip', '')
    else:
        repo_name = os.path.basename(repo_path)
    
    output_file_scenario1 = os.path.join(output_dir, f"{repo_name}_scenario1.jsonl")
    output_file_scenario2 = os.path.join(output_dir, f"{repo_name}_scenario2.jsonl")
    output_file_merged = os.path.join(output_dir, f"{repo_name}_merged.jsonl")
    
    print(f"\n{'='*70}")
    print(f"正在处理: {repo_name}")
    print(f"路径: {repo_path}")
    print(f"输出文件: {output_file_merged}")
    print(f"{'='*70}")
    
    scenario1_success = False
    scenario2_success = False
    scenario1_data = []
    scenario2_data = []
    
    # 执行scenario1
    print(f"\n[Scenario1] 正在生成问答对...")
    cmd_scenario1 = [
        sys.executable,
        "src/main.py",
        "scenario1",
        "--repository", repo_path,
        "--output", output_file_scenario1,
        "--num-samples", str(num_samples),
        "--format", "raw"
    ]
    
    try:
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        result1 = subprocess.run(
            cmd_scenario1,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            env=env
        )
        
        if result1.returncode == 0 and os.path.exists(output_file_scenario1):
            scenario1_success = True
            try:
                with open(output_file_scenario1, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        scenario1_data = data
                        print(f"  [成功] Scenario1: 生成了 {len(scenario1_data)} 个问答对")
                    else:
                        print(f"  [警告] Scenario1: 数据格式不正确")
            except Exception as e:
                print(f"  [警告] Scenario1: 读取数据失败: {str(e)}")
        else:
            print(f"  [失败] Scenario1: 处理失败")
            if result1.stderr:
                error_msg = result1.stderr[:300].replace('\n', ' ')
                print(f"    错误: {error_msg}")
    except Exception as e:
        try:
            error_str = str(e)
        except UnicodeEncodeError:
            error_str = repr(e)
        print(f"  [异常] Scenario1: {error_str}")
    
    # 执行scenario2
    print(f"\n[Scenario2] 正在生成设计方案...")
    cmd_scenario2 = [
        sys.executable,
        "src/main.py",
        "scenario2",
        "--repository", repo_path,
        "--output", output_file_scenario2,
        "--num-samples", str(num_samples),
        "--format", "raw"
    ]
    
    try:
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        result2 = subprocess.run(
            cmd_scenario2,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            env=env
        )
        
        if result2.returncode == 0 and os.path.exists(output_file_scenario2):
            scenario2_success = True
            try:
                with open(output_file_scenario2, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        scenario2_data = data
                        print(f"  [成功] Scenario2: 生成了 {len(scenario2_data)} 个设计方案")
                    else:
                        print(f"  [警告] Scenario2: 数据格式不正确")
            except Exception as e:
                print(f"  [警告] Scenario2: 读取数据失败: {str(e)}")
        else:
            print(f"  [失败] Scenario2: 处理失败")
            if result2.stderr:
                error_msg = result2.stderr[:300].replace('\n', ' ')
                print(f"    错误: {error_msg}")
    except Exception as e:
        try:
            error_str = str(e)
        except UnicodeEncodeError:
            error_str = repr(e)
        print(f"  [异常] Scenario2: {error_str}")
    
    # 合并数据
    merged_data = []
    if scenario1_data:
        merged_data.extend(scenario1_data)
    if scenario2_data:
        merged_data.extend(scenario2_data)
    
    if merged_data:
        try:
            with open(output_file_merged, 'w', encoding='utf-8') as f:
                json.dump(merged_data, f, ensure_ascii=False, indent=2)
            print(f"\n[合并] 成功合并数据到: {output_file_merged}")
            print(f"  总计: {len(merged_data)} 条数据 (Scenario1: {len(scenario1_data)}, Scenario2: {len(scenario2_data)})")
            
            # 清理临时文件
            if os.path.exists(output_file_scenario1):
                os.remove(output_file_scenario1)
            if os.path.exists(output_file_scenario2):
                os.remove(output_file_scenario2)
            
            return True
        except Exception as e:
            print(f"\n[失败] 合并数据失败: {str(e)}")
            return False
    else:
        print(f"\n[失败] 没有可合并的数据")
        return False

def main():
    code_dir = r"D:\Code\DataPreparation4CodeLLM\codedata"
    output_dir = r"data/output/codedata"
    
    os.makedirs(output_dir, exist_ok=True)
    
    # 获取所有代码库（ZIP文件和目录）
    repos = []
    if os.path.exists(code_dir):
        for item in os.listdir(code_dir):
            item_path = os.path.join(code_dir, item)
            # 包括ZIP文件和目录
            if (os.path.isfile(item_path) and item.lower().endswith('.zip')) or \
               (os.path.isdir(item_path) and item not in ['__pycache__', '.git']):
                repos.append(item_path)
    
    if not repos:
        print(f"在 {code_dir} 目录下未找到代码库")
        return
    
    print(f"\n找到 {len(repos)} 个代码库需要处理:")
    for i, repo in enumerate(repos, 1):
        repo_name = os.path.basename(repo)
        if repo_name.lower().endswith('.zip'):
            repo_name = repo_name[:-4]
        print(f"  {i}. {repo_name}")
    
    print(f"\n输出目录: {output_dir}")
    print(f"每个代码库生成: {10000} 个样本 (Scenario1 + Scenario2)")
    print(f"\n开始批量处理...\n")
    
    # 批量处理
    success_count = 0
    fail_count = 0
    
    for i, repo_path in enumerate(repos, 1):
        print(f"\n进度: [{i}/{len(repos)}]")
        if process_repository(repo_path, output_dir, num_samples=10000):
            success_count += 1
        else:
            fail_count += 1
    
    # 输出统计信息
    print(f"\n{'='*70}")
    print(f"批量处理完成!")
    print(f"成功: {success_count} 个")
    print(f"失败: {fail_count} 个")
    print(f"总计: {len(repos)} 个")
    print(f"输出目录: {output_dir}")
    print(f"{'='*70}\n")
    
    # 列出生成的文件
    if success_count > 0:
        print("生成的文件:")
        total_size = 0
        total_items = 0
        scenario1_count = 0
        scenario2_count = 0
        
        for file in sorted(os.listdir(output_dir)):
            if file.endswith('_merged.jsonl'):
                file_path = os.path.join(output_dir, file)
                file_size = os.path.getsize(file_path)
                total_size += file_size
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        if isinstance(data, list):
                            count = len(data)
                            total_items += count
                            # 统计scenario1和scenario2的数量
                            s1_count = sum(1 for item in data if item.get('metadata', {}).get('scenario') == 'scenario1' or 'question' in item)
                            s2_count = sum(1 for item in data if item.get('metadata', {}).get('scenario') == 'scenario2' or 'design_proposal' in item)
                            scenario1_count += s1_count
                            scenario2_count += s2_count
                            print(f"  - {file}: {count} 条数据 (Scenario1: {s1_count}, Scenario2: {s2_count}) ({file_size / 1024:.2f} KB)")
                        else:
                            print(f"  - {file}: ({file_size / 1024:.2f} KB)")
                except:
                    print(f"  - {file}: ({file_size / 1024:.2f} KB)")
        
        print(f"\n总计:")
        print(f"  - 总文件大小: {total_size / 1024:.2f} KB ({total_size / 1024 / 1024:.2f} MB)")
        if total_items > 0:
            print(f"  - 总数据条数: {total_items} 条")
            print(f"    * Scenario1 (问答对): {scenario1_count} 条")
            print(f"    * Scenario2 (设计方案): {scenario2_count} 条")

if __name__ == "__main__":
    main()

