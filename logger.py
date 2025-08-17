"""
统一日志模块
- 日志级别：INFO 以上
- 输出：控制台 + logs/YYYY-MM-DD.log
- 用于策略运行、异常、熔断记录
"""
import logging
import os
from datetime import datetime, UTC

# 确保日志目录存在
os.makedirs("logs", exist_ok=True)

# 日志格式
fmt = "%(asctime)s [%(levelname)s] %(message)s"

# 设置日志配置
logging.basicConfig(
    level=logging.INFO,
    format=fmt,
    handlers=[
        logging.FileHandler(f"logs/{datetime.now(UTC):%Y-%m-%d}.log"),
        logging.StreamHandler()
    ]
)

# 获取日志记录器
logger = logging.getLogger("BTCH-DOGE-ETH")