# 消息处理模块
import json
from typing import Optional
from bot.commands import CommandManager
from api.client import APIManager
from db.manager import DBManager
from config import Config

class MessageHandler:
    def __init__(self, websocket):
        self.websocket = websocket
        self.db_manager = DBManager()
        self.api_manager = APIManager()
        self.command_manager = CommandManager(self)
    
    async def send_group_msg(self, group_id, text):
        """发送群消息"""
        payload = {
            "action": "send_group_msg",
            "params": {
                "group_id": group_id,
                "message": text
            }
        }
        await self.websocket.send(json.dumps(payload))
    
    async def handle_message(self, message):
        """处理群消息"""
        try:
            msg_data = json.loads(message)
        except:
            return
        
        if msg_data.get("meta_event_type") == "heartbeat":
            return
        
        if msg_data.get("post_type") == "message" and msg_data.get("message_type") == "group":
            received_group_id = int(msg_data.get("group_id", 0))
            
            # 检查群聊是否在允许的列表中
            if received_group_id not in Config.ALLOWED_GROUPS:
                return
            
            text = str(msg_data.get("raw_message", "")).strip()
            sender_id = str(msg_data.get("user_id", ""))
            
            if text.startswith("/"):
                command_parts = text[1:].split(" ", 1)
                command = command_parts[0]
                args = command_parts[1] if len(command_parts) > 1 else ""
                
                # 检查是否是团队管理命令或基础命令
                # 基础命令可以在未关联团队的群里使用
                allowed_commands = ["创建团队", "添加群聊", "移除群聊", "团队列表", "删除团队", "帮助", "特权用户", "设置"]
                
                if command not in allowed_commands:
                    # 非基础命令需要检查群聊是否关联了团队
                    team_info = self.db_manager.get_team_by_group_id(received_group_id)
                    if not team_info:
                        await self.send_group_msg(received_group_id, "❌ 当前群聊还未关联团队，请联系管理员创建团队")
                        return
                
                # 处理命令，传递群聊ID
                await self.command_manager.handle(command, args, sender_id, received_group_id)
    
    async def get_user_info(self, platform: str, handle: str):
        """获取用户信息"""
        client = self.api_manager.get_client(platform)
        if client:
            return await client.get_user_info(handle)
        return False, "不支持的平台", {}
    
    async def get_weekly_stats(self, platform: str, handle: str):
        """获取每周统计数据"""
        client = self.api_manager.get_client(platform)
        if client:
            return await client.get_weekly_stats(handle)
        return {"submissions": 0, "solved": 0}
