"""
AI 自适应波动率止损
- 用 15 min ATR、盘口 spread、资金费率预测下一根 TrueRange
- 动态止损 = 预测值 × 1.8
- 训练数据可用历史 15 min OHLCV，也可 dummy 启动
"""
import pandas as pd, numpy as np, joblib
import talib
from xgboost import XGBRegressor

class VolPredictor:
    def __init__(self):
        try:
            self.model = joblib.load("vol_model.pkl")
        except FileNotFoundError:
            self.train_dummy()

    def train_dummy(self):
        df = pd.DataFrame({
            "high": np.random.rand(1000) * 0.1,
            "low":  np.random.rand(1000) * 0.1,
            "close": np.random.rand(1000) * 0.1,
            "ask": np.random.rand(1000) * 0.1 + 0.05,
            "bid": np.random.rand(1000) * 0.1,
            "funding_rate": np.random.randn(1000) * 0.001
        })
        df["atr"] = talib.ATR(df["high"], df["low"], df["close"], timeperiod=14)
        df["spread"] = (df["ask"] - df["bid"]) / df["close"]
        df["y"] = talib.TRANGE(df["high"], df["low"], df["close"]).shift(-1)
        df = df.dropna()
        self.model = XGBRegressor(n_estimators=200, max_depth=4).fit(
            df[["atr", "spread", "funding_rate"]], df["y"])
        joblib.dump(self.model, "vol_model.pkl")

    def predict(self, atr, spread, funding):
        return self.model.predict([[atr, spread, funding]])[0]