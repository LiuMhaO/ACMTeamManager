# 命令管理模块
from typing import Dict, Callable, Awaitable
import time
import sqlite3
from datetime import datetime, timedelta
from config import Config

class CommandManager:
    def __init__(self, message_handler):
        self.message_handler = message_handler
        self.commands: Dict[str, Callable[[str, str, int], Awaitable[None]]] = {}
        self._register_commands()
    
    def _register_commands(self):
        """注册所有命令"""
        # 团队管理命令（仅特权用户）
        self.commands["创建团队"] = self._handle_create_team
        self.commands["添加群聊"] = self._handle_add_group
        self.commands["移除群聊"] = self._handle_remove_group
        self.commands["团队列表"] = self._handle_team_list
        self.commands["删除团队"] = self._handle_delete_team
        
        # 成员管理命令
        self.commands["申请加入"] = self._handle_apply_join
        self.commands["处理申请"] = self._handle_process_applications
        self.commands["批准申请"] = self._handle_approve_application
        self.commands["拒绝申请"] = self._handle_reject_application
        self.commands["团队成员"] = self._handle_team_members
        self.commands["添加成员"] = self._handle_add_member
        self.commands["移除成员"] = self._handle_remove_member
        self.commands["修改成员"] = self._handle_update_member
        
        # 平台绑定命令
        self.commands["绑定"] = self._handle_bind
        self.commands["解绑"] = self._handle_unbind
        self.commands["个人信息"] = self._handle_personal_info
        
        # 比赛管理命令
        self.commands["添加比赛"] = self._handle_add_competition
        self.commands["删除比赛"] = self._handle_remove_competition
        self.commands["修改比赛"] = self._handle_update_competition
        self.commands["比赛列表"] = self._handle_competition_list
        self.commands["比赛倒计时"] = self._handle_competition_countdown
        
        # 其他命令
        self.commands["帮助"] = self._handle_help
        self.commands["设置"] = self._handle_settings
        self.commands["特权用户"] = self._handle_privileged_users
    
    def _is_privileged(self, user_id: str) -> bool:
        """检查用户是否有特权"""
        # 确保user_id是字符串类型
        user_id_str = str(user_id).strip()
        # 检查是否在特权用户列表中
        for privileged_user in Config.PRIVILEGED_USERS:
            privileged_user_str = str(privileged_user).strip()
            if user_id_str == privileged_user_str:
                return True
        return False
    
    async def handle(self, command: str, args: str, user_id: str, group_id: int):
        """处理命令"""
        if command in self.commands:
            await self.commands[command](args, user_id, group_id)
        else:
            await self.message_handler.send_group_msg(group_id, "未知命令，请使用 /帮助 查看可用命令")
    
    # 实验室管理命令
    async def _handle_create_team(self, args: str, user_id: str, group_id: int):
        """处理创建团队命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        team_name = args.strip()
        if not team_name:
            await self.message_handler.send_group_msg(group_id, "❌ 请输入团队名称，格式: /创建团队 <团队名称>")
            return
        
        # 检查群聊是否已经关联了团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if team_info:
            await self.message_handler.send_group_msg(group_id, f"❌ 当前群聊已经关联了团队: {team_info[1]}")
            return
        
        # 创建团队
        team_id = self.message_handler.db_manager.create_team(team_name)
        if team_id > 0:
            # 将当前群聊添加到团队
            self.message_handler.db_manager.add_team_group(team_id, group_id)
            await self.message_handler.send_group_msg(group_id, f"✅ 团队创建成功！\n团队名称: {team_name}\n团队ID: {team_id}\n当前群聊已关联到该团队")
        else:
            await self.message_handler.send_group_msg(group_id, "❌ 团队创建失败，请检查团队名称是否已存在")
    
    async def _handle_add_group(self, args: str, user_id: str, group_id: int):
        """处理添加群聊到团队命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        parts = args.split(" ", 1)
        if len(parts) < 2:
            await self.message_handler.send_group_msg(group_id, "❌ 格式错误，请使用: /添加群聊 <团队ID> <群聊ID>")
            return
        
        try:
            team_id = int(parts[0])
            target_group_id = int(parts[1])
        except ValueError:
            await self.message_handler.send_group_msg(group_id, "❌ 团队ID和群聊ID必须是数字")
            return
        
        # 检查团队是否存在
        teams = self.message_handler.db_manager.get_all_teams()
        team_exists = any(team[0] == team_id for team in teams)
        if not team_exists:
            await self.message_handler.send_group_msg(group_id, f"❌ 团队ID {team_id} 不存在")
            return
        
        # 添加群聊到团队
        self.message_handler.db_manager.add_team_group(team_id, target_group_id)
        await self.message_handler.send_group_msg(group_id, f"✅ 群聊 {target_group_id} 已成功添加到团队 {team_id}")
    
    async def _handle_remove_group(self, args: str, user_id: str, group_id: int):
        """处理从团队移除群聊命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        parts = args.split(" ", 1)
        if len(parts) < 2:
            await self.message_handler.send_group_msg(group_id, "❌ 格式错误，请使用: /移除群聊 <团队ID> <群聊ID>")
            return
        
        try:
            team_id = int(parts[0])
            target_group_id = int(parts[1])
        except ValueError:
            await self.message_handler.send_group_msg(group_id, "❌ 团队ID和群聊ID必须是数字")
            return
        
        # 移除群聊
        self.message_handler.db_manager.remove_team_group(team_id, target_group_id)
        await self.message_handler.send_group_msg(group_id, f"✅ 群聊 {target_group_id} 已成功从团队 {team_id} 移除")
    
    async def _handle_delete_team(self, args: str, user_id: str, group_id: int):
        """处理删除团队命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        team_id = args.strip()
        if not team_id.isdigit():
            await self.message_handler.send_group_msg(group_id, "❌ 团队ID必须是数字")
            return
        
        # 检查团队是否存在
        teams = self.message_handler.db_manager.get_all_teams()
        team_exists = any(team[0] == int(team_id) for team in teams)
        if not team_exists:
            await self.message_handler.send_group_msg(group_id, f"❌ 团队ID {team_id} 不存在")
            return
        
        # 删除团队
        self.message_handler.db_manager.delete_team(int(team_id))
        await self.message_handler.send_group_msg(group_id, f"✅ 团队 {team_id} 已成功删除")
    
    async def _handle_team_list(self, args: str, user_id: str, group_id: int):
        """处理查看团队列表命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        # 获取所有团队
        teams = self.message_handler.db_manager.get_all_teams()
        
        if not teams:
            await self.message_handler.send_group_msg(group_id, "目前还没有创建任何团队")
            return
        
        reply = "🏫 团队列表 🏫\n"
        for team_id, team_name in teams:
            # 获取团队关联的群聊
            conn = sqlite3.connect(self.message_handler.db_manager.db_file)
            c = conn.cursor()
            c.execute("SELECT group_id FROM team_groups WHERE team_id=?", (team_id,))
            groups = c.fetchall()
            conn.close()
            
            group_list = ", ".join([str(g[0]) for g in groups]) if groups else "无"
            reply += f"- ID: {team_id}, 名称: {team_name}, 群聊: {group_list}\n"
        
        await self.message_handler.send_group_msg(group_id, reply)
    
    # 成员管理命令
    async def _handle_apply_join(self, args: str, user_id: str, group_id: int):
        """处理申请加入团队命令"""
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队，请联系管理员创建团队")
            return
        
        parts = args.split(" ", 1)
        if len(parts) < 2:
            await self.message_handler.send_group_msg(group_id, "❌ 格式错误，请使用: /申请加入 <姓名> <入学年份>")
            return
        
        name = parts[0].strip()
        enrollment_year = parts[1].strip()
        
        team_id = team_info[0]
        # 检查是否已经是团队成员
        member_info = self.message_handler.db_manager.get_team_member(team_id, user_id)
        if member_info:
            await self.message_handler.send_group_msg(group_id, "❌ 你已经是团队成员了")
            return
        
        # 添加申请
        self.message_handler.db_manager.add_member_application(
            team_id, user_id, name, enrollment_year
        )
        await self.message_handler.send_group_msg(group_id, "✅ 申请已提交，请等待管理员审批")
    
    async def _handle_process_applications(self, args: str, user_id: str, group_id: int):
        """处理待审批的申请命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        team_id = team_info[0]
        # 获取待处理的申请
        applications = self.message_handler.db_manager.get_pending_applications(team_id)
        
        if not applications:
            await self.message_handler.send_group_msg(group_id, "当前没有待处理的申请")
            return
        
        reply = "📋 待处理的申请 📋\n"
        for app_id, qq_id, name, enrollment_year, apply_time in applications:
            apply_time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(apply_time))
            reply += f"- ID: {app_id}, QQ: {qq_id}, 姓名: {name}, 入学年份: {enrollment_year}, 申请时间: {apply_time_str}\n"
        reply += "\n使用 /批准申请 <ID> 或 /拒绝申请 <ID> 处理单个申请"
        reply += "\n使用 /批准申请 批量 <ID1> <ID2> ... 或 /拒绝申请 批量 <ID1> <ID2> ... 批量处理"
        
        await self.message_handler.send_group_msg(group_id, reply)
    
    async def _handle_approve_application(self, args: str, user_id: str, group_id: int):
        """处理批准申请命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        if not args.strip():
            await self.message_handler.send_group_msg(group_id, "❌ 请输入申请ID，格式: /批准申请 <申请ID> 或 /批准申请 批量 <ID1> <ID2> ...")
            return
        
        parts = args.split()
        
        # 批量处理
        if parts[0].lower() == "批量":
            if len(parts) < 2:
                await self.message_handler.send_group_msg(group_id, "❌ 批量处理需要指定至少一个申请ID")
                return
            
            approved_ids = []
            for app_id_str in parts[1:]:
                if app_id_str.isdigit():
                    self.message_handler.db_manager.approve_application(int(app_id_str))
                    approved_ids.append(app_id_str)
            
            if approved_ids:
                await self.message_handler.send_group_msg(group_id, f"✅ 已批量批准申请: {', '.join(approved_ids)}")
            else:
                await self.message_handler.send_group_msg(group_id, "❌ 没有有效的申请ID被批准")
        else:
            # 单个处理
            application_id = parts[0]
            if not application_id.isdigit():
                await self.message_handler.send_group_msg(group_id, "❌ 申请ID必须是数字")
                return
            
            # 批准申请
            self.message_handler.db_manager.approve_application(int(application_id))
            await self.message_handler.send_group_msg(group_id, f"✅ 申请 {application_id} 已批准")

    async def _handle_reject_application(self, args: str, user_id: str, group_id: int):
        """处理拒绝申请命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        if not args.strip():
            await self.message_handler.send_group_msg(group_id, "❌ 请输入申请ID，格式: /拒绝申请 <申请ID> 或 /拒绝申请 批量 <ID1> <ID2> ...")
            return
        
        parts = args.split()
        
        # 批量处理
        if parts[0].lower() == "批量":
            if len(parts) < 2:
                await self.message_handler.send_group_msg(group_id, "❌ 批量处理需要指定至少一个申请ID")
                return
            
            rejected_ids = []
            for app_id_str in parts[1:]:
                if app_id_str.isdigit():
                    self.message_handler.db_manager.reject_application(int(app_id_str))
                    rejected_ids.append(app_id_str)
            
            if rejected_ids:
                await self.message_handler.send_group_msg(group_id, f"✅ 已批量拒绝申请: {', '.join(rejected_ids)}")
            else:
                await self.message_handler.send_group_msg(group_id, "❌ 没有有效的申请ID被拒绝")
        else:
            # 单个处理
            application_id = parts[0]
            if not application_id.isdigit():
                await self.message_handler.send_group_msg(group_id, "❌ 申请ID必须是数字")
                return
            
            # 拒绝申请
            self.message_handler.db_manager.reject_application(int(application_id))
            await self.message_handler.send_group_msg(group_id, f"✅ 申请 {application_id} 已拒绝")

    async def _handle_team_members(self, args: str, user_id: str, group_id: int):
        """处理查看团队成员命令"""
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        team_id = team_info[0]
        team_name = team_info[1]
        # 获取团队成员
        members = self.message_handler.db_manager.get_team_members(team_id)
        
        if not members:
            await self.message_handler.send_group_msg(group_id, "团队还没有成员")
            return
        
        reply = f"👥 {team_name} 成员列表 👥\n"
        for qq_id, name, enrollment_year, join_time in members:
            join_time_str = time.strftime("%Y-%m-%d", time.localtime(join_time))
            reply += f"- QQ: {qq_id}, 姓名: {name}, 入学年份: {enrollment_year}, 加入时间: {join_time_str}\n"
        
        await self.message_handler.send_group_msg(group_id, reply)
    
    async def _handle_add_member(self, args: str, user_id: str, group_id: int):
        """处理添加成员命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        parts = args.split(" ", 2)
        if len(parts) < 3:
            await self.message_handler.send_group_msg(group_id, "❌ 格式错误，请使用: /添加成员 <QQ号> <姓名> <入学年份>")
            return
        
        qq_id = parts[0].strip()
        name = parts[1].strip()
        enrollment_year = parts[2].strip()
        
        team_id = team_info[0]
        # 添加成员
        self.message_handler.db_manager.add_team_member(team_id, qq_id, name, enrollment_year)
        await self.message_handler.send_group_msg(group_id, f"✅ 成员 {name} (QQ: {qq_id}) 已添加到团队")

    async def _handle_remove_member(self, args: str, user_id: str, group_id: int):
        """处理移除成员命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        qq_id = args.strip()
        if not qq_id:
            await self.message_handler.send_group_msg(group_id, "❌ 请输入要移除的成员QQ号，格式: /移除成员 <QQ号>")
            return
        
        team_id = team_info[0]
        # 移除成员
        self.message_handler.db_manager.remove_team_member(team_id, qq_id)
        await self.message_handler.send_group_msg(group_id, f"✅ 成员 (QQ: {qq_id}) 已从团队移除")

    async def _handle_update_member(self, args: str, user_id: str, group_id: int):
        """处理修改成员信息命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        parts = args.split(" ", 3)
        if len(parts) < 3:
            await self.message_handler.send_group_msg(group_id, "❌ 格式错误，请使用: /修改成员 <QQ号> <姓名> <入学年份>")
            return
        
        qq_id = parts[0].strip()
        name = parts[1].strip()
        enrollment_year = parts[2].strip()
        
        team_id = team_info[0]
        # 更新成员信息
        self.message_handler.db_manager.update_team_member(team_id, qq_id, name, enrollment_year)
        await self.message_handler.send_group_msg(group_id, f"✅ 成员 (QQ: {qq_id}) 信息已更新")

    # 平台绑定命令
    async def _handle_bind(self, args: str, user_id: str, group_id: int):
        """处理绑定平台账号命令"""
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        team_id = team_info[0]
        # 检查是否是团队成员
        member_info = self.message_handler.db_manager.get_team_member(team_id, user_id)
        if not member_info:
            await self.message_handler.send_group_msg(group_id, "❌ 你还不是团队成员，请先申请加入")
            return
        
        parts = args.split(" ", 1)
        if len(parts) < 2:
            await self.message_handler.send_group_msg(group_id, "❌ 绑定格式错误，请使用: /绑定 <平台> <账号>\n支持的平台: codeforces, atcoder, luogu")
            return
        
        platform = parts[0].lower()
        handle = parts[1].strip()
        
        if platform not in Config.SUPPORTED_PLATFORMS:
            await self.message_handler.send_group_msg(group_id, f"❌ 不支持的平台，请选择: {', '.join(Config.SUPPORTED_PLATFORMS)}")
            return
        
        # 验证账号
        success, info, _ = await self.message_handler.get_user_info(platform, handle)
        if success:
            self.message_handler.db_manager.add_user_platform(team_id, user_id, platform, handle)
            await self.message_handler.send_group_msg(group_id, f"✅ 绑定成功！\n平台: {platform}\n账号: {handle}\n{info}")
        else:
            await self.message_handler.send_group_msg(group_id, f"❌ 绑定失败: {info}")
    
    async def _handle_unbind(self, args: str, user_id: str, group_id: int):
        """处理解绑平台账号命令"""
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        platform = args.strip().lower()
        if not platform:
            await self.message_handler.send_group_msg(group_id, "❌ 解绑格式错误，请使用: /解绑 <平台>")
            return
        
        if platform not in Config.SUPPORTED_PLATFORMS:
            await self.message_handler.send_group_msg(group_id, f"❌ 不支持的平台，请选择: {', '.join(Config.SUPPORTED_PLATFORMS)}")
            return
        
        team_id = team_info[0]
        # 检查是否已绑定
        platform_info = self.message_handler.db_manager.get_user_platform(team_id, user_id, platform)
        if not platform_info:
            await self.message_handler.send_group_msg(group_id, f"❌ 你还未绑定 {platform} 账号")
            return
        
        self.message_handler.db_manager.remove_user_platform(team_id, user_id, platform)
        await self.message_handler.send_group_msg(group_id, f"✅ 已成功解绑 {platform} 账号")
    
    async def _handle_personal_info(self, args: str, user_id: str, group_id: int):
        """处理查看个人信息命令"""
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        team_id = team_info[0]
        # 检查是否是团队成员
        member_info = self.message_handler.db_manager.get_team_member(team_id, user_id)
        if not member_info:
            await self.message_handler.send_group_msg(group_id, "❌ 你还不是团队成员，请先申请加入")
            return
        
        name, enrollment_year, join_time = member_info
        join_time_str = time.strftime("%Y-%m-%d", time.localtime(join_time))
        
        # 获取平台绑定
        platforms = self.message_handler.db_manager.get_user_platforms(team_id, user_id)
        
        reply = f"👤 个人信息\n姓名: {name}\n入学年份: {enrollment_year}\n加入时间: {join_time_str}\n\n平台绑定:\n"
        if platforms:
            for platform, handle in platforms:
                reply += f"- {platform}: {handle}\n"
        else:
            reply += "暂无平台绑定\n"
        
        await self.message_handler.send_group_msg(group_id, reply)
    
    # 比赛管理命令
    async def _handle_add_competition(self, args: str, user_id: str, group_id: int):
        """处理添加比赛命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        parts = args.split(" ", 3)
        if len(parts) < 4:
            await self.message_handler.send_group_msg(group_id, "❌ 格式错误，请使用: /添加比赛 <名称> <地点> <日期> <类型>\n类型: xcpc 或 other")
            return
        
        name = parts[0].strip()
        location = parts[1].strip()
        date = parts[2].strip()
        competition_type = parts[3].strip().lower()
        
        if competition_type not in ["xcpc", "other"]:
            await self.message_handler.send_group_msg(group_id, "❌ 比赛类型必须是 xcpc 或 other")
            return
        
        team_id = team_info[0]
        # 添加比赛
        competition_id = self.message_handler.db_manager.add_competition(
            team_id, name, location, date, competition_type
        )
        await self.message_handler.send_group_msg(group_id, f"✅ 比赛添加成功！\n比赛ID: {competition_id}\n名称: {name}\n地点: {location}\n日期: {date}\n类型: {competition_type}")
    
    async def _handle_remove_competition(self, args: str, user_id: str, group_id: int):
        """处理删除比赛命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        competition_id = args.strip()
        if not competition_id.isdigit():
            await self.message_handler.send_group_msg(group_id, "❌ 比赛ID必须是数字")
            return
        
        # 删除比赛
        self.message_handler.db_manager.remove_competition(int(competition_id))
        await self.message_handler.send_group_msg(group_id, f"✅ 比赛 {competition_id} 已删除")
    
    async def _handle_update_competition(self, args: str, user_id: str, group_id: int):
        """处理修改比赛命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        parts = args.split(" ", 4)
        if len(parts) < 5:
            await self.message_handler.send_group_msg(group_id, "❌ 格式错误，请使用: /修改比赛 <比赛ID> <名称> <地点> <日期> <类型>")
            return
        
        competition_id = parts[0].strip()
        if not competition_id.isdigit():
            await self.message_handler.send_group_msg(group_id, "❌ 比赛ID必须是数字")
            return
        
        name = parts[1].strip()
        location = parts[2].strip()
        date = parts[3].strip()
        competition_type = parts[4].strip().lower()
        
        if competition_type not in ["xcpc", "other"]:
            await self.message_handler.send_group_msg(group_id, "❌ 比赛类型必须是 xcpc 或 other")
            return
        
        # 更新比赛
        self.message_handler.db_manager.update_competition(
            int(competition_id), name, location, date, competition_type
        )
        await self.message_handler.send_group_msg(group_id, f"✅ 比赛 {competition_id} 已更新")
    
    async def _handle_competition_list(self, args: str, user_id: str, group_id: int):
        """处理查看比赛列表命令"""
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        team_id = team_info[0]
        team_name = team_info[1]
        # 获取未来的比赛
        competitions = self.message_handler.db_manager.get_future_competitions(team_id)
        
        if not competitions:
            await self.message_handler.send_group_msg(group_id, "当前没有未来的比赛")
            return
        
        reply = f"📅 {team_name} 比赛计划表 📅\n"
        for comp_id, name, location, date, comp_type in competitions:
            reply += f"- ID: {comp_id}, 名称: {name}, 地点: {location}, 日期: {date}, 类型: {comp_type}\n"
        
        await self.message_handler.send_group_msg(group_id, reply)
    
    async def _handle_competition_countdown(self, args: str, user_id: str, group_id: int):
        """处理查看比赛倒计时命令"""
        # 获取群聊关联的团队
        team_info = self.message_handler.db_manager.get_team_by_group_id(group_id)
        if not team_info:
            await self.message_handler.send_group_msg(group_id, "❌ 当前群聊还未关联团队")
            return
        
        competition_id = args.strip()
        if not competition_id.isdigit():
            await self.message_handler.send_group_msg(group_id, "❌ 比赛ID必须是数字")
            return
        
        # 获取比赛信息
        competition = self.message_handler.db_manager.get_competition(int(competition_id))
        if not competition:
            await self.message_handler.send_group_msg(group_id, f"❌ 比赛ID {competition_id} 不存在")
            return
        
        name, location, date, comp_type = competition
        
        # 计算倒计时
        try:
            comp_date = datetime.strptime(date, "%Y-%m-%d")
            today = datetime.now()
            delta = comp_date - today
            days = delta.days
            
            if days < 0:
                await self.message_handler.send_group_msg(group_id, f"比赛 {name} 已经结束")
            else:
                await self.message_handler.send_group_msg(group_id, f"⏰ 比赛倒计时 ⏰\n名称: {name}\n日期: {date}\n距离比赛还有 {days} 天")
        except ValueError:
            await self.message_handler.send_group_msg(group_id, "❌ 日期格式错误，请使用 YYYY-MM-DD 格式")
    
    # 其他命令
    async def _handle_help(self, args: str, user_id: str, group_id: int):
        """处理帮助命令"""
        help_text = "📚 可用命令:\n"
        
        # 基础命令
        help_text += "\n=== 基础命令 ===\n"
        help_text += "/申请加入 <姓名> <入学年份> - 申请加入团队\n"
        help_text += "/个人信息 - 查看个人信息和平台绑定\n"
        help_text += "/绑定 <平台> <账号> - 绑定OJ账号\n"
        help_text += "/解绑 <平台> - 解绑OJ账号\n"
        help_text += "/比赛列表 - 查看团队比赛计划\n"
        help_text += "/比赛倒计时 <比赛ID> - 查看比赛倒计时\n"
        help_text += "/帮助 - 查看帮助信息\n"
        
        # 特权命令（仅特权用户可见）
        if self._is_privileged(user_id):
            help_text += "\n=== 特权命令 ===\n"
            help_text += "/创建团队 <名称> - 创建新团队\n"
            help_text += "/添加群聊 <团队ID> <群聊ID> - 添加群聊到团队\n"
            help_text += "/移除群聊 <团队ID> <群聊ID> - 从团队移除群聊\n"
            help_text += "/删除团队 <团队ID> - 删除团队\n"
            help_text += "/团队列表 - 查看所有团队\n"
            help_text += "/处理申请 - 处理待审批的成员申请\n"
            help_text += "/批准申请 <申请ID> - 批准成员申请\n"
            help_text += "/批准申请 批量 <ID1> <ID2> ... - 批量批准申请\n"
            help_text += "/拒绝申请 <申请ID> - 拒绝成员申请\n"
            help_text += "/拒绝申请 批量 <ID1> <ID2> ... - 批量拒绝申请\n"
            help_text += "/团队成员 - 查看团队所有成员\n"
            help_text += "/添加成员 <QQ号> <姓名> <入学年份> - 直接添加成员\n"
            help_text += "/移除成员 <QQ号> - 移除团队成员\n"
            help_text += "/修改成员 <QQ号> <姓名> <入学年份> - 修改成员信息\n"
            help_text += "/添加比赛 <名称> <地点> <日期> <类型> - 添加比赛\n"
            help_text += "/删除比赛 <比赛ID> - 删除比赛\n"
            help_text += "/修改比赛 <比赛ID> <名称> <地点> <日期> <类型> - 修改比赛\n"
            help_text += "/特权用户 - 查看特权用户列表\n"
            help_text += "/设置 - 特权用户设置（开发中）\n"
        
        help_text += f"\n支持的平台: {', '.join(Config.SUPPORTED_PLATFORMS)}"
        
        await self.message_handler.send_group_msg(group_id, help_text)
    
    async def _handle_settings(self, args: str, user_id: str, group_id: int):
        """处理设置命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        # 这里可以添加各种设置功能
        # 例如：添加/删除特权用户、添加/删除允许的群聊等
        await self.message_handler.send_group_msg(group_id, "⚙️ 特权设置功能开发中...")

    async def _handle_privileged_users(self, args: str, user_id: str, group_id: int):
        """处理查看特权用户命令（仅特权用户可用）"""
        if not self._is_privileged(user_id):
            await self.message_handler.send_group_msg(group_id, "❌ 权限不足，此命令仅特权用户可用")
            return
        
        reply = "👑 特权用户列表 👑\n"
        for i, privileged_user in enumerate(Config.PRIVILEGED_USERS, 1):
            reply += f"{i}. {privileged_user}\n"
        
        await self.message_handler.send_group_msg(group_id, reply)
