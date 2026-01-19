"""
GitHub接口模块
负责与GitHub API交互和代码仓克隆
"""

import os
import shutil
import tempfile
import zipfile
import urllib.request
import uuid
from pathlib import Path
from typing import Optional, Dict, Any
from github import Github
from github.GithubException import GithubException
from git import Repo
import time


class GitHubClient:
    """GitHub客户端类"""
    
    def __init__(self, token: Optional[str] = None, timeout: int = 30, max_retries: int = 3):
        """
        初始化GitHub客户端
        
        Args:
            token: GitHub Personal Access Token
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
        """
        self.token = token or os.getenv('GITHUB_TOKEN', '')
        self.timeout = timeout
        self.max_retries = max_retries
        
        if self.token:
            self.github = Github(self.token, timeout=timeout)
        else:
            self.github = Github(timeout=timeout)
    
    def get_repository(self, repo_path: str):
        """
        获取GitHub仓库对象
        
        Args:
            repo_path: 仓库路径，格式：owner/repo 或 github.com/owner/repo
            
        Returns:
            GitHub仓库对象
        """
        # 清理仓库路径
        repo_path = repo_path.replace('github.com/', '').replace('https://', '').replace('http://', '')
        repo_path = repo_path.strip('/')
        
        try:
            return self.github.get_repo(repo_path)
        except GithubException as e:
            raise Exception(f"获取仓库失败: {e}")
    
    def clone_repository(self, repo_path: str, local_path: Optional[str] = None, 
                        depth: Optional[int] = None, use_zip: bool = False) -> str:
        """
        克隆GitHub仓库到本地（支持git clone、zip下载和本地目录）
        
        Args:
            repo_path: 仓库路径（格式：owner/repo）、本地zip文件路径或本地目录路径
            local_path: 本地保存路径，如果为None则使用临时目录（仅用于下载场景）
            depth: 克隆深度（浅克隆），如果为None则完整克隆（仅用于git clone）
            use_zip: 是否使用zip方式下载（True=zip，False=git clone）
            
        Returns:
            本地仓库路径
        """
        # 检查是否是本地目录路径
        if os.path.isdir(repo_path):
            print(f"检测到本地目录，直接使用: {repo_path}")
            return os.path.abspath(repo_path)
        
        # 检查是否是本地zip文件路径
        if os.path.isfile(repo_path) and repo_path.lower().endswith('.zip'):
            return self._extract_zip_file(repo_path, local_path)
        
        # 检查是否是zip URL
        if repo_path.startswith('http') and repo_path.endswith('.zip'):
            return self._download_and_extract_zip(repo_path, local_path)
        
        # 如果指定使用zip方式，或者git clone失败时尝试zip
        if use_zip:
            return self._download_repository_as_zip(repo_path, local_path)
        
        # 默认使用git clone
        try:
            return self._clone_with_git(repo_path, local_path, depth)
        except Exception as e:
            # git clone失败时，尝试使用zip方式
            print(f"Git clone失败，尝试使用zip方式下载: {e}")
            return self._download_repository_as_zip(repo_path, local_path)
    
    def _clone_with_git(self, repo_path: str, local_path: Optional[str] = None,
                       depth: Optional[int] = None) -> str:
        """使用git clone方式下载仓库"""
        # 构建克隆URL
        if self.token:
            # 使用token进行认证（私有仓库）
            clone_url = f"https://{self.token}@github.com/{repo_path}.git"
        else:
            clone_url = f"https://github.com/{repo_path}.git"
        
        # 确定本地路径
        if local_path is None:
            temp_dir = tempfile.mkdtemp(prefix='github_repo_')
            local_path = os.path.join(temp_dir, repo_path.split('/')[-1])
        
        # 确保目录存在
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        
        # 如果目录已存在，先删除
        if os.path.exists(local_path):
            shutil.rmtree(local_path)
        
        # 克隆参数
        clone_kwargs = {'url': clone_url}
        if depth:
            clone_kwargs['depth'] = depth
        
        # 执行克隆
        retries = 0
        while retries < self.max_retries:
            try:
                Repo.clone_from(**clone_kwargs, to_path=local_path)
                return local_path
            except Exception as e:
                retries += 1
                if retries >= self.max_retries:
                    raise Exception(f"克隆仓库失败（重试{self.max_retries}次）: {e}")
                time.sleep(2 ** retries)  # 指数退避
        
        return local_path
    
    def _download_repository_as_zip(self, repo_path: str, 
                                    local_path: Optional[str] = None) -> str:
        """
        从GitHub下载仓库的zip文件并解压
        
        Args:
            repo_path: 仓库路径（格式：owner/repo）
            local_path: 本地保存路径
            
        Returns:
            解压后的本地仓库路径
        """
        # 清理仓库路径
        repo_path = repo_path.replace('github.com/', '').replace('https://', '').replace('http://', '')
        repo_path = repo_path.strip('/')
        
        # 构建zip下载URL（GitHub的zip下载URL格式）
        zip_url = f"https://github.com/{repo_path}/archive/refs/heads/main.zip"
        
        # 如果main分支不存在，尝试master分支
        alt_zip_url = f"https://github.com/{repo_path}/archive/refs/heads/master.zip"
        
        # 确定临时zip文件路径
        temp_dir = tempfile.mkdtemp(prefix='github_repo_')
        zip_file_path = os.path.join(temp_dir, f"{repo_path.split('/')[-1]}.zip")
        
        # 确定解压路径
        if local_path is None:
            local_path = os.path.join(temp_dir, repo_path.split('/')[-1])
        
        # 确保目录存在
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        
        # 如果目录已存在，先删除
        if os.path.exists(local_path):
            shutil.rmtree(local_path)
        
        # 下载zip文件
        retries = 0
        while retries < self.max_retries:
            try:
                # 尝试main分支
                try:
                    self._download_file(zip_url, zip_file_path)
                except Exception:
                    # 如果main分支失败，尝试master分支
                    print(f"尝试master分支...")
                    self._download_file(alt_zip_url, zip_file_path)
                
                # 解压zip文件
                return self._extract_zip_file(zip_file_path, local_path)
                
            except Exception as e:
                retries += 1
                if retries >= self.max_retries:
                    raise Exception(f"下载zip文件失败（重试{self.max_retries}次）: {e}")
                time.sleep(2 ** retries)  # 指数退避
        
        return local_path
    
    def _download_file(self, url: str, file_path: str) -> None:
        """下载文件"""
        # 添加请求头（某些情况下可能需要）
        headers = {}
        if self.token:
            headers['Authorization'] = f'token {self.token}'
        
        req = urllib.request.Request(url, headers=headers)
        
        with urllib.request.urlopen(req, timeout=self.timeout) as response:
            with open(file_path, 'wb') as f:
                shutil.copyfileobj(response, f)
    
    def _download_and_extract_zip(self, zip_url: str, 
                                  local_path: Optional[str] = None) -> str:
        """
        下载zip文件并解压
        
        Args:
            zip_url: zip文件的URL
            local_path: 本地保存路径
            
        Returns:
            解压后的本地路径
        """
        # 确定临时zip文件路径
        temp_dir = tempfile.mkdtemp(prefix='github_repo_')
        zip_file_path = os.path.join(temp_dir, 'repo.zip')
        
        # 确定解压路径
        if local_path is None:
            # 从URL推断仓库名称
            repo_name = zip_url.split('/')[-1].replace('.zip', '')
            local_path = os.path.join(temp_dir, repo_name)
        
        # 下载zip文件
        self._download_file(zip_url, zip_file_path)
        
        # 解压zip文件
        return self._extract_zip_file(zip_file_path, local_path)
    
    def _extract_zip_file(self, zip_file_path: str, 
                         extract_path: Optional[str] = None) -> str:
        """
        解压zip文件
        
        Args:
            zip_file_path: zip文件路径
            extract_path: 解压目标路径，如果为None则解压到zip文件同目录
            
        Returns:
            解压后的目录路径
        """
        if not os.path.exists(zip_file_path):
            raise FileNotFoundError(f"Zip文件不存在: {zip_file_path}")
        
        # 确定解压路径
        if extract_path is None:
            extract_path = os.path.join(os.path.dirname(zip_file_path), 
                                      Path(zip_file_path).stem)
        
        # 如果目录已经存在，说明已经解压过，直接返回
        if os.path.exists(extract_path) and os.path.isdir(extract_path):
            # 检查目录是否为空，如果为空则继续解压
            try:
                if os.listdir(extract_path):
                    return extract_path
            except Exception:
                # 如果无法读取目录，继续解压
                pass
        
        # 确保目录存在
        os.makedirs(extract_path, exist_ok=True)
        
        # 解压zip文件
        with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
            zip_ref.extractall(extract_path)
        
        # GitHub的zip文件通常包含一个顶层目录（repo-name-main或repo-name-master）
        # 检查是否需要进入这个目录
        extracted_items = os.listdir(extract_path)
        if len(extracted_items) == 1:
            item_path = os.path.join(extract_path, extracted_items[0])
            if os.path.isdir(item_path):
                # 如果只有一个目录，将其内容移到外层
                # 先获取子目录的内容
                subdir_contents = os.listdir(item_path)
                # 将子目录的内容移动到外层
                for item in subdir_contents:
                    src = os.path.join(item_path, item)
                    dst = os.path.join(extract_path, item)
                    # 如果目标已存在，先删除
                    if os.path.exists(dst):
                        if os.path.isdir(dst):
                            shutil.rmtree(dst)
                        else:
                            os.remove(dst)
                    shutil.move(src, dst)
                # 删除空的子目录
                try:
                    os.rmdir(item_path)
                except OSError:
                    pass
        
        # 清理zip文件
        try:
            os.remove(zip_file_path)
        except Exception:
            pass
        
        return extract_path
    
    def get_repository_info(self, repo_path: str) -> Dict[str, Any]:
        """
        获取仓库信息
        
        Args:
            repo_path: 仓库路径
            
        Returns:
            仓库信息字典
        """
        repo = self.get_repository(repo_path)
        
        return {
            'name': repo.name,
            'full_name': repo.full_name,
            'description': repo.description,
            'language': repo.language,
            'languages': repo.get_languages(),
            'stars': repo.stargazers_count,
            'forks': repo.forks_count,
            'created_at': repo.created_at.isoformat() if repo.created_at else None,
            'updated_at': repo.updated_at.isoformat() if repo.updated_at else None,
            'default_branch': repo.default_branch,
            'is_private': repo.private,
            'topics': repo.get_topics(),
            'size': repo.size  # KB
        }
    
    def list_files(self, repo_path: str, path: str = '', 
                   recursive: bool = True) -> list:
        """
        列出仓库中的文件
        
        Args:
            repo_path: 仓库路径
            path: 目录路径
            recursive: 是否递归
            
        Returns:
            文件路径列表
        """
        repo = self.get_repository(repo_path)
        files = []
        
        try:
            contents = repo.get_contents(path)
            
            if isinstance(contents, list):
                for content in contents:
                    if content.type == 'file':
                        files.append(content.path)
                    elif content.type == 'dir' and recursive:
                        files.extend(self.list_files(repo_path, content.path, recursive))
            else:
                if contents.type == 'file':
                    files.append(contents.path)
        except Exception as e:
            print(f"警告: 列出文件失败 {path}: {e}")
        
        return files
    
    def get_file_content(self, repo_path: str, file_path: str, 
                        branch: Optional[str] = None) -> str:
        """
        获取文件内容
        
        Args:
            repo_path: 仓库路径
            file_path: 文件路径
            branch: 分支名称，如果为None则使用默认分支
            
        Returns:
            文件内容
        """
        repo = self.get_repository(repo_path)
        
        try:
            if branch:
                content = repo.get_contents(file_path, ref=branch)
            else:
                content = repo.get_contents(file_path)
            
            if content.encoding == 'base64':
                import base64
                return base64.b64decode(content.content).decode('utf-8')
            else:
                return content.decoded_content.decode('utf-8')
        except Exception as e:
            raise Exception(f"获取文件内容失败 {file_path}: {e}")
    
    def cleanup_temp_repo(self, local_path: str) -> None:
        """
        清理临时仓库
        
        Args:
            local_path: 本地仓库路径
        """
        if os.path.exists(local_path):
            try:
                shutil.rmtree(local_path)
            except Exception as e:
                print(f"警告: 清理临时仓库失败: {e}")

