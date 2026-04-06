# API客户端模块
import httpx
import time
from typing import Dict, List, Optional, Tuple, Any

class BaseAPIClient:
    """基础API客户端"""
    def __init__(self, timeout: int = 10, retry: int = 3):
        self.timeout = timeout
        self.retry = retry
    
    async def _request(self, url: str, method: str = "GET", data: Optional[Dict] = None) -> Optional[Dict]:
        """发送HTTP请求"""
        for i in range(self.retry):
            try:
                async with httpx.AsyncClient() as client:
                    if method == "GET":
                        response = await client.get(url, timeout=self.timeout)
                    else:
                        response = await client.post(url, json=data, timeout=self.timeout)
                    response.raise_for_status()
                    return response.json()
            except Exception as e:
                if i == self.retry - 1:
                    print(f"API请求失败: {e}")
                await asyncio.sleep(1)
        return None

class CodeforcesAPIClient(BaseAPIClient):
    """Codeforces API客户端"""
    BASE_URL = "https://codeforces.com/api"
    
    async def get_user_info(self, handle: str) -> Tuple[bool, str, Optional[Dict]]:
        """获取用户信息"""
        url = f"{self.BASE_URL}/user.info?handles={handle}"
        data = await self._request(url)
        if data and data.get("status") == "OK":
            user = data.get("result", [])[0]
            rating = user.get("rating", 0)
            rank = user.get("rank", "Unrated")
            info = f"段位: {rank}, 分数: {rating}"
            return True, info, user
        return False, "CF查无此人或网络错误", None
    
    async def get_user_status(self, handle: str, count: int = 100) -> Tuple[bool, List[Dict]]:
        """获取用户提交记录"""
        url = f"{self.BASE_URL}/user.status?handle={handle}&from=1&count={count}"
        data = await self._request(url)
        if data and data.get("status") == "OK":
            return True, data.get("result", [])
        return False, []

class AtCoderAPIClient(BaseAPIClient):
    """AtCoder API客户端"""
    BASE_URL = "https://atcoder.jp"
    
    async def get_user_info(self, handle: str) -> Tuple[bool, str, Optional[Dict]]:
        """获取用户信息"""
        url = f"{self.BASE_URL}/users/{handle}"
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=self.timeout)
                response.raise_for_status()
                # 这里需要解析HTML，简化处理
                info = f"AtCoder用户: {handle}"
                return True, info, {"handle": handle}
        except Exception as e:
            return False, "AtCoder查无此人或网络错误", None
    
    async def get_user_submissions(self, handle: str, count: int = 100) -> Tuple[bool, List[Dict]]:
        """获取用户提交记录"""
        url = f"{self.BASE_URL}/users/{handle}/submissions"
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=self.timeout)
                response.raise_for_status()
                # 这里需要解析HTML，简化处理
                return True, []
        except Exception as e:
            return False, []

class LuoguAPIClient(BaseAPIClient):
    """洛谷API客户端"""
    BASE_URL = "https://www.luogu.com.cn"
    
    async def get_user_info(self, handle: str) -> Tuple[bool, str, Optional[Dict]]:
        """获取用户信息"""
        url = f"{self.BASE_URL}/user/{handle}"
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=self.timeout)
                response.raise_for_status()
                # 这里需要解析HTML，简化处理
                info = f"洛谷用户: {handle}"
                return True, info, {"handle": handle}
        except Exception as e:
            return False, "洛谷查无此人或网络错误", None
    
    async def get_user_submissions(self, handle: str, count: int = 100) -> Tuple[bool, List[Dict]]:
        """获取用户提交记录"""
        url = f"{self.BASE_URL}/user/{handle}/submissions"
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=self.timeout)
                response.raise_for_status()
                # 这里需要解析HTML，简化处理
                return True, []
        except Exception as e:
            return False, []

class APIManager:
    """API管理器"""
    def __init__(self, timeout: int = 10, retry: int = 3):
        self.clients = {
            "codeforces": CodeforcesAPIClient(timeout, retry),
            "atcoder": AtCoderAPIClient(timeout, retry),
            "luogu": LuoguAPIClient(timeout, retry)
        }
    
    def get_client(self, platform: str) -> Optional[BaseAPIClient]:
        """获取平台API客户端"""
        return self.clients.get(platform.lower())
    
    async def get_user_info(self, platform: str, handle: str) -> Tuple[bool, str, Optional[Dict]]:
        """获取用户信息"""
        client = self.get_client(platform)
        if client:
            return await client.get_user_info(handle)
        return False, "不支持的平台", None
    
    async def get_user_submissions(self, platform: str, handle: str, count: int = 100) -> Tuple[bool, List[Dict]]:
        """获取用户提交记录"""
        client = self.get_client(platform)
        if client:
            return await client.get_user_submissions(handle, count)
        return False, []

import asyncio
