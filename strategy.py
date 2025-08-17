"""
三币轮动策略核心
- 币种：BTC 3×, ETH 3×, DOGE 2.5×
- 入口：15 min K 线 + AI 动态止损
- 谁先满足三维共振就立即下单
- 单笔风险锁死 0.3 % NAV
"""
import ccxt
import talib
import time
import threading
import datetime
import pandas as pd
import os
from dotenv import load_dotenv

from logger import logger
from safe_retry import safe_retry
from ml_model import VolPredictor
from risk_mgmt import RiskManager
from event_engine import WhaleWatcher

load_dotenv()

SYMBOLS = {
    "BTCUSDT": {"leverage": 3.0, "risk": 0.003},
    "ETHUSDT": {"leverage": 3.0, "risk": 0.003},
    "DOGEUSDT": {"leverage": 2.5, "risk": 0.003}
}


class TriStrategy:
    def __init__(self):
        # 如需直连，把 proxies 整段删掉即可
        self.ex = ccxt.binance({
            "apiKey": os.getenv("BINANCE_API_KEY"),
            "secret": os.getenv("BINANCE_SECRET"),
            "sandbox": False,
            "options": {"defaultType": "future"}
        })
        self.vol = VolPredictor()
        self.rm = RiskManager()
        self.daily_high = None

    # ---------- 通用封装 ----------
    @safe_retry()
    def balance(self):
        return float(self.ex.fetch_balance()["USDT"]["free"])

    @safe_retry()
    def ohlcv(self, sym, limit=200):
        return pd.DataFrame(
            self.ex.fetch_ohlcv(sym, "15m", limit=limit),
            columns=["ts", "o", "h", "l", "c", "v"]
        )

    @safe_retry()
    def book(self, sym):
        ob = self.ex.fetch_order_book(sym)
        last = self.ex.fetch_ticker(sym)["last"]
        return float(ob["bids"][0][0]), float(ob["asks"][0][0]), last

    @safe_retry()
    def funding(self, sym):
        # ✅ 使用 ccxt 官方 fetch_funding_rate
        return float(self.ex.fetch_funding_rate(sym)["fundingRate"])

    # ---------- 信号逻辑 ----------
    def trend_score(self, df):
        c = df["c"].iloc[-1]
        hma55 = talib.WMA(df["c"], timeperiod=55).iloc[-1]
        ema144 = talib.EMA(df["c"], timeperiod=144).iloc[-1]
        return int(c > hma55 and c > ema144)

    def signal(self, sym):
        df = self.ohlcv(sym)
        bid, ask, price = self.book(sym)
        spread = (ask - bid) / price
        atr = talib.ATR(df["h"], df["l"], df["c"], timeperiod=14).iloc[-1]
        pred_tr = self.vol.predict(atr, spread, self.funding(sym))
        score = 40 * self.trend_score(df)
        score += 30 * 0 + 30 * 0  # 占位
        if score >= 75:
            sl = price - 1.8 * pred_tr
            tp = price + 3 * pred_tr
            return "buy", sl, tp
        return None, None, None

    # ---------- 下单 & 风控 ----------
    def pos_size(self, sym, price, sl):
        cfg = SYMBOLS[sym]
        nav = self.balance()
        risk = nav * cfg["risk"]
        size = risk / abs(price - sl)
        max_not = nav * cfg["leverage"] / price
        return min(size, max_not)

    def kill_switch(self):
        for sym in SYMBOLS:
            try:
                self.ex.cancel_all_orders(sym)
                pos = self.ex.fetch_positions([sym])
                if pos and float(pos[0]["contracts"]):
                    side = "sell" if pos[0]["side"] == "long" else "buy"
                    amt = abs(float(pos[0]["contracts"]))
                    self.ex.create_order(sym, "market", side, amt)
            except Exception as e:
                logger.error(f"kill-switch {sym}: {e}")

    # ---------- 主循环 ----------
    def run(self):
        self.daily_high = self.balance()
        threading.Thread(
            target=lambda: WhaleWatcher(self.on_event).start(),
            daemon=True
        ).start()

        while True:
            try:
                nav = self.balance()
                if self.rm.daily_drawdown(nav, self.daily_high):
                    self.kill_switch()
                    break
                if self.rm.in_blackout():
                    time.sleep(60)
                    continue

                for sym in SYMBOLS:
                    side, sl, tp = self.signal(sym)
                    if side:
                        price = self.book(sym)[2]
                        size = self.pos_size(sym, price, sl)
                        self.ex.set_leverage(SYMBOLS[sym]["leverage"], sym)
                        self.ex.create_order(sym, "market", "buy", size)
                        self.ex.create_order(
                            sym, "stop_market", "sell", size,
                            params={"stopPrice": sl}
                        )
                        self.ex.create_order(
                            sym, "take_profit_market", "sell", size,
                            params={"stopPrice": tp}
                        )
                        logger.info(
                            f"{sym} LONG {size:.0f}@{price:.4f} "
                            f"SL={sl:.4f} TP={tp:.4f}"
                        )
                time.sleep(30)
            except KeyboardInterrupt:
                self.kill_switch()
                break
            except Exception as e:
                logger.exception(e)

    def on_event(self, typ, val):
        logger.warning(f"{typ} {val} → kill-switch")
        self.kill_switch()