# 主程序入口
import asyncio
import websockets
from bot.handler import MessageHandler
from config import Config

async def bot_main():
    uri = Config.WS_URL
    print("🚀 机器人启动中...")
    print(f"📡 连接地址: {uri}")
    print(f"👥 允许的群聊: {Config.ALLOWED_GROUPS}")
    print("-" * 50)
    
    while True:
        try:
            print("🔗 正在连接NapCatQQ...")
            async with websockets.connect(uri) as websocket:
                print("✅ 成功连接到NapCatQQ！")
                print("-" * 50)
                
                # 初始化消息处理器（不需要传入群聊ID，会动态处理）
                message_handler = MessageHandler(websocket)
                
                while True:
                    message = await websocket.recv()
                    await message_handler.handle_message(message)
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            print("⏳ 5秒后重试...")
            await asyncio.sleep(5)

if __name__ == "__main__":
    try:
        asyncio.run(bot_main())
    except KeyboardInterrupt:
        print("\n👋 机器人已停止")
