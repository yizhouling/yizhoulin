"""
风控层
- 日最大回撤 7 % 触发 kill-switch
- 美国宏观数据 & 链上黑天鹅时间窗口停开
"""
import datetime, pytz
from logger import logger

class RiskManager:
    MAX_DD = 0.07
    BLACKOUT = [
        ("2025-08-01 20:30", "2025-08-01 21:30"),
        ("2025-08-12 20:30", "2025-08-12 21:30"),
        ("2025-09-05 20:30", "2025-09-05 21:30"),
        ("2025-09-11 20:30", "2025-09-11 21:30"),
        ("2025-09-17 20:30", "2025-09-17 22:00"),
    ]

    def daily_drawdown(self, nav, high):
        return (high - nav) / high >= self.MAX_DD

    def in_blackout(self):
        utc = datetime.datetime.utcnow().replace(tzinfo=pytz.UTC)
        for s, e in self.BLACKOUT:
            s = datetime.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=pytz.UTC)
            e = datetime.datetime.strptime(e, "%Y-%m-%d %H:%M").replace(tzinfo=pytz.UTC)
            if s <= utc <= e:
                return True
        return False