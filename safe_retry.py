"""
异常重连装饰器 + kill-switch
- 网络异常自动重试 5 次，指数回退
- 达到阈值触发 kill-switch（全部平仓+退出）
"""
import functools, time, ccxt, logging
logger = logging.getLogger("BTCH-DOGE-ETH")

def safe_retry(max_tries=5, delay=2, backoff=2, fatal=(ccxt.ExchangeError,)):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            tries, d = 0, delay
            while tries < max_tries:
                try:
                    return fn(*a, **kw)
                except fatal as e:
                    logger.error(f"Fatal: {e} → exit")
                    raise SystemExit(1)
                except Exception as e:
                    tries += 1
                    logger.warning(f"{fn.__name__} retry {tries}/{max_tries}: {e}")
                    time.sleep(d)
                    d *= backoff
            logger.error(f"{fn.__name__} exhausted → kill-switch")
            a[0].kill_switch()
            raise SystemExit(1)
        return wrapper
    return decorator