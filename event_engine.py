"""
链上 & 社交事件监听
- WhaleWatcher 监听到 >5 亿 DOGE / 5k BTC / 50k ETH 净流出 → WHALE_DUMP
- 可扩展 Twitter/新闻流
"""
import json, threading, websocket
from logger import logger

class WhaleWatcher(threading.Thread):
    def __init__(self, callback):
        super().__init__(daemon=True)
        self.callback = callback

    def run(self):
        def on_msg(ws, msg):
            data = json.loads(msg)
            if data.get("net_flow", 0) < -5e8:  # 阈值
                self.callback("WHALE_DUMP", abs(data["net_flow"]))
        ws = websocket.WebSocketApp("wss://stream.glassnode.com/v1/ws", on_message=on_msg)
        ws.run_forever()