# 配置文件

class Config:
    # NapCatQQ WebSocket地址
    WS_URL = "ws://127.0.0.1:3001"
    
    # 权限配置
    PRIVILEGED_USERS = ["2789411794", "3390038158", "3632878514"]  # 特权用户QQ号列表
    ALLOWED_GROUPS = [185761170, 1093677962, 1031984979]  # 允许使用机器人的群聊列表
    
    # 支持的平台
    SUPPORTED_PLATFORMS = ["codeforces", "atcoder", "luogu"]  # 支持的OJ平台
