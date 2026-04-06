# 数据库管理模块
import sqlite3
import time
from typing import List, Tuple, Optional

class DBManager:
    def __init__(self, db_file: str = "bot.db"):
        self.db_file = db_file
        self.init_db()
    
    def init_db(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        
        # 团队表
        c.execute('''CREATE TABLE IF NOT EXISTS teams
                     (team_id INTEGER PRIMARY KEY, team_name TEXT UNIQUE, create_time REAL)''')
        
        # 群聊-团队关联表
        c.execute('''CREATE TABLE IF NOT EXISTS team_groups
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, team_id INTEGER, group_id INTEGER UNIQUE, 
                      FOREIGN KEY (team_id) REFERENCES teams(team_id))''')
        
        # 团队成员表
        c.execute('''CREATE TABLE IF NOT EXISTS team_members
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, team_id INTEGER, qq_id TEXT, name TEXT, 
                      enrollment_year TEXT, join_time REAL, 
                      FOREIGN KEY (team_id) REFERENCES teams(team_id))''')
        
        # 成员申请表
        c.execute('''CREATE TABLE IF NOT EXISTS member_applications
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, team_id INTEGER, qq_id TEXT, name TEXT, 
                      enrollment_year TEXT, apply_time REAL, status TEXT DEFAULT 'pending', 
                      FOREIGN KEY (team_id) REFERENCES teams(team_id))''')
        
        # 用户平台绑定表
        c.execute('''CREATE TABLE IF NOT EXISTS user_platforms
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, team_id INTEGER, qq_id TEXT, platform TEXT, 
                      handle TEXT, bind_time REAL, 
                      FOREIGN KEY (team_id) REFERENCES teams(team_id))''')
        
        # 比赛表
        c.execute('''CREATE TABLE IF NOT EXISTS competitions
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, team_id INTEGER, name TEXT, location TEXT, 
                      date TEXT, type TEXT, create_time REAL, 
                      FOREIGN KEY (team_id) REFERENCES teams(team_id))''')
        
        conn.commit()
        conn.close()
    
    # 实验室相关方法
    def create_team(self, team_name: str) -> int:
        """创建团队"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            # 检查团队名称是否已存在
            c.execute("SELECT team_id FROM teams WHERE team_name=?", (team_name,))
            result = c.fetchone()
            if result:
                return result[0]
            
            # 查找最小的可用ID
            c.execute("SELECT team_id FROM teams ORDER BY team_id ASC")
            existing_ids = [row[0] for row in c.fetchall()]
            
            # 找到最小的未使用ID
            new_id = 1
            for id in existing_ids:
                if id == new_id:
                    new_id += 1
                else:
                    break
            
            # 创建团队
            c.execute("INSERT INTO teams (team_id, team_name, create_time) VALUES (?, ?, ?)", (new_id, team_name, time.time()))
            conn.commit()
            return new_id
        finally:
            conn.close()
    
    def add_team_group(self, team_id: int, group_id: int):
        """添加群聊到团队"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            c.execute("INSERT OR IGNORE INTO team_groups (team_id, group_id) VALUES (?, ?)", (team_id, group_id))
            conn.commit()
        finally:
            conn.close()
    
    def remove_team_group(self, team_id: int, group_id: int):
        """从团队移除群聊"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            c.execute("DELETE FROM team_groups WHERE team_id=? AND group_id=?", (team_id, group_id))
            conn.commit()
        finally:
            conn.close()
    
    def get_team_by_group_id(self, group_id: int) -> Optional[Tuple[int, str]]:
        """通过群聊ID获取团队信息"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute('''SELECT teams.team_id, teams.team_name 
                     FROM teams JOIN team_groups ON teams.team_id = team_groups.team_id 
                     WHERE team_groups.group_id=?''', (group_id,))
        result = c.fetchone()
        conn.close()
        return result
    
    def get_all_teams(self) -> List[Tuple[int, str]]:
        """获取所有团队"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute("SELECT team_id, team_name FROM teams")
        result = c.fetchall()
        conn.close()
        return result
    
    def delete_team(self, team_id: int):
        """删除团队及其相关数据"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            # 级联删除相关数据
            # 删除群聊关联
            c.execute("DELETE FROM team_groups WHERE team_id=?", (team_id,))
            # 删除成员
            c.execute("DELETE FROM team_members WHERE team_id=?", (team_id,))
            # 删除申请表
            c.execute("DELETE FROM member_applications WHERE team_id=?", (team_id,))
            # 删除平台绑定
            c.execute("DELETE FROM user_platforms WHERE team_id=?", (team_id,))
            # 删除比赛
            c.execute("DELETE FROM competitions WHERE team_id=?", (team_id,))
            # 删除团队本身
            c.execute("DELETE FROM teams WHERE team_id=?", (team_id,))
            conn.commit()
        finally:
            conn.close()
    
    # 成员申请相关方法
    def add_member_application(self, team_id: int, qq_id: str, name: str, enrollment_year: str):
        """添加成员申请"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            # 检查是否已存在待处理的申请
            c.execute("SELECT id FROM member_applications WHERE team_id=? AND qq_id=? AND status='pending'", 
                      (team_id, qq_id))
            if not c.fetchone():
                c.execute("INSERT INTO member_applications (team_id, qq_id, name, enrollment_year, apply_time) VALUES (?, ?, ?, ?, ?)", (team_id, qq_id, name, enrollment_year, time.time()))
                conn.commit()
        finally:
            conn.close()
    
    def get_pending_applications(self, team_id: int) -> List[Tuple[int, str, str, str, float]]:
        """获取待处理的成员申请"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute('''SELECT id, qq_id, name, enrollment_year, apply_time 
                     FROM member_applications WHERE team_id=? AND status='pending' ORDER BY apply_time''', (team_id,))
        result = c.fetchall()
        conn.close()
        return result
    
    def approve_application(self, application_id: int):
        """批准成员申请"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            # 获取申请信息
            c.execute("SELECT team_id, qq_id, name, enrollment_year FROM member_applications WHERE id=?", (application_id,))
            app_info = c.fetchone()
            if app_info:
                team_id, qq_id, name, enrollment_year = app_info
                # 检查是否已存在该成员
                c.execute("SELECT id FROM team_members WHERE team_id=? AND qq_id=?", (team_id, qq_id))
                if not c.fetchone():
                    # 添加成员
                    c.execute("INSERT INTO team_members (team_id, qq_id, name, enrollment_year, join_time) VALUES (?, ?, ?, ?, ?)", (team_id, qq_id, name, enrollment_year, time.time()))
                # 更新申请状态
                c.execute("UPDATE member_applications SET status='approved' WHERE id=?", (application_id,))
                conn.commit()
        finally:
            conn.close()
    
    def reject_application(self, application_id: int):
        """拒绝成员申请"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            c.execute("UPDATE member_applications SET status='rejected' WHERE id=?", (application_id,))
            conn.commit()
        finally:
            conn.close()
    
    # 成员管理相关方法
    def add_team_member(self, team_id: int, qq_id: str, name: str, enrollment_year: str):
        """添加团队成员"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            # 检查是否已存在该成员
            c.execute("SELECT id FROM team_members WHERE team_id=? AND qq_id=?", (team_id, qq_id))
            if not c.fetchone():
                c.execute("INSERT INTO team_members (team_id, qq_id, name, enrollment_year, join_time) VALUES (?, ?, ?, ?, ?)", (team_id, qq_id, name, enrollment_year, time.time()))
                conn.commit()
        finally:
            conn.close()
    
    def remove_team_member(self, team_id: int, qq_id: str):
        """移除团队成员"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            c.execute("DELETE FROM team_members WHERE team_id=? AND qq_id=?", (team_id, qq_id))
            conn.commit()
        finally:
            conn.close()
    
    def update_team_member(self, team_id: int, qq_id: str, name: str, enrollment_year: str):
        """更新团队成员信息"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            c.execute("UPDATE team_members SET name=?, enrollment_year=? WHERE team_id=? AND qq_id=?", 
                      (name, enrollment_year, team_id, qq_id))
            conn.commit()
        finally:
            conn.close()
    
    def get_team_members(self, team_id: int) -> List[Tuple[str, str, str, float]]:
        """获取团队所有成员"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute('''SELECT qq_id, name, enrollment_year, join_time 
                     FROM team_members WHERE team_id=? ORDER BY join_time''', (team_id,))
        result = c.fetchall()
        conn.close()
        return result
    
    def get_team_member(self, team_id: int, qq_id: str) -> Optional[Tuple[str, str, str]]:
        """获取团队成员信息"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute("SELECT name, enrollment_year, join_time FROM team_members WHERE team_id=? AND qq_id=?", (team_id, qq_id))
        result = c.fetchone()
        conn.close()
        return result
    
    # 平台绑定相关方法
    def add_user_platform(self, team_id: int, qq_id: str, platform: str, handle: str):
        """添加或更新用户平台绑定"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            # 先删除旧的绑定
            c.execute("DELETE FROM user_platforms WHERE team_id=? AND qq_id=? AND platform=?", (team_id, qq_id, platform))
            # 添加新绑定
            c.execute("INSERT INTO user_platforms (team_id, qq_id, platform, handle, bind_time) VALUES (?, ?, ?, ?, ?)", (team_id, qq_id, platform, handle, time.time()))
            conn.commit()
        finally:
            conn.close()
    
    def remove_user_platform(self, team_id: int, qq_id: str, platform: str):
        """解除用户平台绑定"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            c.execute("DELETE FROM user_platforms WHERE team_id=? AND qq_id=? AND platform=?", (team_id, qq_id, platform))
            conn.commit()
        finally:
            conn.close()
    
    def get_user_platform(self, team_id: int, qq_id: str, platform: str) -> Optional[Tuple[str, float]]:
        """获取用户平台绑定信息"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute("SELECT handle, bind_time FROM user_platforms WHERE team_id=? AND qq_id=? AND platform=?", 
                  (team_id, qq_id, platform))
        result = c.fetchone()
        conn.close()
        return result
    
    def get_user_platforms(self, team_id: int, qq_id: str) -> List[Tuple[str, str]]:
        """获取用户所有平台绑定"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute("SELECT platform, handle FROM user_platforms WHERE team_id=? AND qq_id=?", (team_id, qq_id))
        result = c.fetchall()
        conn.close()
        return result
    
    def get_team_platforms(self, team_id: int, platform: Optional[str] = None) -> List[Tuple[str, str, str]]:
        """获取团队所有用户的平台绑定"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        if platform:
            c.execute('''SELECT user_platforms.qq_id, team_members.name, user_platforms.handle 
                         FROM user_platforms JOIN team_members ON user_platforms.qq_id = team_members.qq_id 
                         WHERE user_platforms.team_id=? AND user_platforms.platform=?''', (team_id, platform))
        else:
            c.execute('''SELECT user_platforms.qq_id, team_members.name, user_platforms.platform, user_platforms.handle 
                         FROM user_platforms JOIN team_members ON user_platforms.qq_id = team_members.qq_id 
                         WHERE user_platforms.team_id=?''', (team_id,))
        result = c.fetchall()
        conn.close()
        return result
    
    # 比赛相关方法
    def add_competition(self, team_id: int, name: str, location: str, date: str, competition_type: str):
        """添加比赛"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            c.execute("INSERT INTO competitions (team_id, name, location, date, type, create_time) VALUES (?, ?, ?, ?, ?, ?)", (team_id, name, location, date, competition_type, time.time()))
            conn.commit()
            return c.lastrowid
        finally:
            conn.close()
    
    def remove_competition(self, competition_id: int):
        """删除比赛"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            c.execute("DELETE FROM competitions WHERE id=?", (competition_id,))
            conn.commit()
        finally:
            conn.close()
    
    def update_competition(self, competition_id: int, name: str, location: str, date: str, competition_type: str):
        """更新比赛信息"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        try:
            c.execute("UPDATE competitions SET name=?, location=?, date=?, type=? WHERE id=?", 
                      (name, location, date, competition_type, competition_id))
            conn.commit()
        finally:
            conn.close()
    
    def get_future_competitions(self, team_id: int) -> List[Tuple[int, str, str, str, str]]:
        """获取未来的比赛"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        today = time.strftime("%Y-%m-%d")
        c.execute('''SELECT id, name, location, date, type 
                     FROM competitions WHERE team_id=? AND date >= ? ORDER BY date''', (team_id, today))
        result = c.fetchall()
        conn.close()
        return result
    
    def get_competition(self, competition_id: int) -> Optional[Tuple[str, str, str, str]]:
        """获取比赛信息"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute("SELECT name, location, date, type FROM competitions WHERE id=?", (competition_id,))
        result = c.fetchone()
        conn.close()
        return result
